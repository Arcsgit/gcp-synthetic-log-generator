use crate::errors::ApiError;
use crate::flatten::extract_array;
use arrow::array::{
    ArrayRef, BooleanBuilder, Float64Builder, Int64Builder, StringBuilder, RecordBatch,
};
use arrow::datatypes::{DataType, Field, Schema};
use parquet::arrow::ArrowWriter;
use parquet::basic::Compression;
use parquet::file::properties::WriterProperties;
use serde_json::Value;
use std::collections::HashMap;
use std::sync::Arc;
use tokio::io::AsyncReadExt;

/// Infer Arrow schema from JSON array
pub fn infer_schema_from_json(array: &[Value]) -> Result<Schema, ApiError> {
    let mut field_types: HashMap<String, DataType> = HashMap::new();

    // Sample first 100 records to infer types
    let sample_size = array.len().min(100);
    
    for item in array.iter().take(sample_size) {
        if let Value::Object(obj) = item {
            for (key, value) in obj {
                let inferred_type = infer_data_type(value);
                
                // Merge types (prefer more general types)
                field_types
                    .entry(key.clone())
                    .and_modify(|existing| {
                        *existing = merge_types(existing, &inferred_type);
                    })
                    .or_insert(inferred_type);
            }
        }
    }

    // Convert to sorted fields for consistency
    let mut fields: Vec<_> = field_types
        .into_iter()
        .map(|(name, data_type)| Field::new(name, data_type, true))
        .collect();
    
    fields.sort_by(|a, b| a.name().cmp(b.name()));

    Ok(Schema::new(fields))
}

/// Infer Arrow DataType from JSON Value
fn infer_data_type(value: &Value) -> DataType {
    match value {
        Value::Null => DataType::Utf8, // Default to string for nulls
        Value::Bool(_) => DataType::Boolean,
        Value::Number(n) => {
            if n.is_i64() {
                DataType::Int64
            } else {
                DataType::Float64
            }
        }
        Value::String(_) => DataType::Utf8,
        Value::Array(_) => DataType::Utf8, // Serialize arrays as JSON strings
        Value::Object(_) => DataType::Utf8, // Serialize objects as JSON strings
    }
}

/// Merge two data types (choose more general type)
fn merge_types(existing: &DataType, new: &DataType) -> DataType {
    match (existing, new) {
        (DataType::Int64, DataType::Float64) | (DataType::Float64, DataType::Int64) => {
            DataType::Float64
        }
        (DataType::Utf8, _) | (_, DataType::Utf8) => DataType::Utf8,
        _ => existing.clone(),
    }
}

/// Convert JSON to Parquet format
pub async fn convert_json_to_parquet<R>(
    reader: &mut R,
    array_path: &str,
    compression: Compression,
) -> Result<(Vec<u8>, usize), ApiError>
where
    R: AsyncReadExt + Unpin,
{
    // Read JSON data
    let mut buffer = Vec::new();
    reader
        .read_to_end(&mut buffer)
        .await
        .map_err(|e| ApiError::IoError(e.to_string()))?;

    let json: Value = serde_json::from_slice(&buffer)?;

    // Extract array based on path
    let array = if array_path == "root" {
        json.as_array()
            .ok_or_else(|| ApiError::ArrayPathNotFound("root".to_string()))?
    } else {
        extract_array(&json, array_path)
            .map_err(|e| ApiError::ArrayPathNotFound(e))?
    };

    if array.is_empty() {
        return Ok((Vec::new(), 0));
    }

    // Infer schema
    let schema = infer_schema_from_json(array)?;
    let schema_ref = Arc::new(schema.clone());

    tracing::info!("Inferred Parquet schema with {} fields", schema.fields().len());

    // Create Parquet writer with properties
    let props = WriterProperties::builder()
        .set_compression(compression)
        .set_dictionary_enabled(true)
        .build();

    let mut parquet_buffer = Vec::new();
    let mut parquet_writer = ArrowWriter::try_new(&mut parquet_buffer, schema_ref.clone(), Some(props))
        .map_err(|e| ApiError::InternalError(format!("Failed to create Parquet writer: {}", e)))?;

    // Convert JSON to RecordBatches and write
    const BATCH_SIZE: usize = 1000;
    let mut record_count = 0;

    for chunk in array.chunks(BATCH_SIZE) {
        let batch = json_to_record_batch(chunk, &schema_ref)?;
        parquet_writer
            .write(&batch)
            .map_err(|e| ApiError::InternalError(format!("Failed to write batch: {}", e)))?;
        record_count += batch.num_rows();
    }

    // Close writer
    parquet_writer
        .close()
        .map_err(|e| ApiError::InternalError(format!("Failed to close writer: {}", e)))?;

    Ok((parquet_buffer, record_count))
}

/// Convert JSON array to Arrow RecordBatch
fn json_to_record_batch(
    json_array: &[Value],
    schema: &Arc<Schema>,
) -> Result<RecordBatch, ApiError> {
    let mut columns: Vec<ArrayRef> = Vec::new();

    for field in schema.fields() {
        let column = match field.data_type() {
            DataType::Boolean => build_boolean_array(json_array, field.name())?,
            DataType::Int64 => build_int64_array(json_array, field.name())?,
            DataType::Float64 => build_float64_array(json_array, field.name())?,
            DataType::Utf8 => build_string_array(json_array, field.name())?,
            _ => {
                return Err(ApiError::InternalError(format!(
                    "Unsupported data type: {:?}",
                    field.data_type()
                )))
            }
        };
        columns.push(column);
    }

    RecordBatch::try_new(schema.clone(), columns)
        .map_err(|e| ApiError::InternalError(format!("Failed to create RecordBatch: {}", e)))
}

fn build_boolean_array(json_array: &[Value], field_name: &str) -> Result<ArrayRef, ApiError> {
    let mut builder = BooleanBuilder::new();
    
    for item in json_array {
        if let Some(obj) = item.as_object() {
            if let Some(value) = obj.get(field_name) {
                match value {
                    Value::Bool(b) => builder.append_value(*b),
                    Value::Null => builder.append_null(),
                    _ => builder.append_null(),
                }
            } else {
                builder.append_null();
            }
        } else {
            builder.append_null();
        }
    }
    
    Ok(Arc::new(builder.finish()))
}

fn build_int64_array(json_array: &[Value], field_name: &str) -> Result<ArrayRef, ApiError> {
    let mut builder = Int64Builder::new();
    
    for item in json_array {
        if let Some(obj) = item.as_object() {
            if let Some(value) = obj.get(field_name) {
                match value {
                    Value::Number(n) => {
                        if let Some(i) = n.as_i64() {
                            builder.append_value(i);
                        } else if let Some(f) = n.as_f64() {
                            builder.append_value(f as i64);
                        } else {
                            builder.append_null();
                        }
                    }
                    Value::Null => builder.append_null(),
                    _ => builder.append_null(),
                }
            } else {
                builder.append_null();
            }
        } else {
            builder.append_null();
        }
    }
    
    Ok(Arc::new(builder.finish()))
}

fn build_float64_array(json_array: &[Value], field_name: &str) -> Result<ArrayRef, ApiError> {
    let mut builder = Float64Builder::new();
    
    for item in json_array {
        if let Some(obj) = item.as_object() {
            if let Some(value) = obj.get(field_name) {
                match value {
                    Value::Number(n) => {
                        if let Some(f) = n.as_f64() {
                            builder.append_value(f);
                        } else {
                            builder.append_null();
                        }
                    }
                    Value::Null => builder.append_null(),
                    _ => builder.append_null(),
                }
            } else {
                builder.append_null();
            }
        } else {
            builder.append_null();
        }
    }
    
    Ok(Arc::new(builder.finish()))
}

fn build_string_array(json_array: &[Value], field_name: &str) -> Result<ArrayRef, ApiError> {
    let mut builder = StringBuilder::new();
    
    for item in json_array {
        if let Some(obj) = item.as_object() {
            if let Some(value) = obj.get(field_name) {
                match value {
                    Value::String(s) => builder.append_value(s),
                    Value::Null => builder.append_null(),
                    Value::Array(_) | Value::Object(_) => {
                        // Serialize complex types as JSON strings
                        let json_str = serde_json::to_string(value).unwrap_or_default();
                        builder.append_value(json_str);
                    }
                    _ => builder.append_value(value.to_string()),
                }
            } else {
                builder.append_null();
            }
        } else {
            builder.append_null();
        }
    }
    
    Ok(Arc::new(builder.finish()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn test_infer_schema() {
        let data = vec![
            json!({"id": 1, "name": "Alice", "score": 95.5, "active": true}),
            json!({"id": 2, "name": "Bob", "score": 87.0, "active": false}),
        ];
        
        let schema = infer_schema_from_json(&data).unwrap();
        assert_eq!(schema.fields().len(), 4);
    }

    #[tokio::test]
    async fn test_convert_json_to_parquet() {
        let json_data = r#"{"logs": [{"a": 1, "b": "test"}, {"a": 2, "b": "hello"}]}"#;
        let mut reader = json_data.as_bytes();

        let (output, count) = convert_json_to_parquet(
            &mut reader,
            "logs",
            Compression::SNAPPY,
        )
        .await
        .unwrap();

        assert_eq!(count, 2);
        assert!(!output.is_empty());
    }
}

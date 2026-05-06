use crate::errors::ApiError;
use crate::flatten::{extract_array, flatten_json};
use csv::Writer;
use indexmap::IndexSet;
use serde_json::Value;
use std::io::Write;
use tokio::io::AsyncReadExt;

/// Convert JSON stream to CSV with streaming processing
pub async fn convert_json_to_csv<R, W>(
    reader: &mut R,
    writer: W,
    array_path: &str,
) -> Result<usize, ApiError>
where
    R: AsyncReadExt + Unpin,
    W: Write,
{
    // Read entire JSON (in production, use streaming parser for very large files)
    let mut buffer = Vec::new();
    reader
        .read_to_end(&mut buffer)
        .await
        .map_err(|e| ApiError::IoError(e.to_string()))?;

    // Parse JSON
    let json: Value = serde_json::from_slice(&buffer)?;

    // Extract array based on path
    let array = if array_path == "root" {
        json.as_array()
            .ok_or_else(|| ApiError::ArrayPathNotFound("root".to_string()))?
    } else {
        extract_array(&json, array_path)
            .map_err(|e| ApiError::ArrayPathNotFound(e))?
    };

    // First pass: discover all unique keys
    let mut all_keys = IndexSet::new();
    for item in array {
        let flat = flatten_json(item);
        for key in flat.keys() {
            all_keys.insert(key.clone());
        }
    }

    // Sort keys alphabetically for consistency
    let mut sorted_keys: Vec<_> = all_keys.into_iter().collect();
    sorted_keys.sort();

    // Write CSV
    let mut csv_writer = Writer::from_writer(writer);

    // Write header
    csv_writer.write_record(&sorted_keys)?;

    // Write data rows
    let mut record_count = 0;
    for (idx, item) in array.iter().enumerate() {
        match write_csv_row(&mut csv_writer, item, &sorted_keys) {
            Ok(_) => record_count += 1,
            Err(e) => {
                tracing::warn!("Error processing row {}: {:?}", idx, e);
                // Continue processing even if a row has errors
            }
        }
    }

    csv_writer.flush()?;
    Ok(record_count)
}

fn write_csv_row<W: Write>(
    writer: &mut Writer<W>,
    value: &Value,
    keys: &[String],
) -> Result<(), csv::Error> {
    let flat = flatten_json(value);
    
    let record: Vec<String> = keys
        .iter()
        .map(|key| flat.get(key).cloned().unwrap_or_default())
        .collect();
    
    writer.write_record(&record)
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::io::AsyncReadExt;

    #[tokio::test]
    async fn test_convert_simple_json() {
        let json_data = r#"{"logs": [{"a": 1, "b": 2}, {"a": 3, "c": 4}]}"#;
        let mut reader = json_data.as_bytes();
        let mut output = Vec::new();

        let count = convert_json_to_csv(&mut reader, &mut output, "logs")
            .await
            .unwrap();

        assert_eq!(count, 2);
        let csv_str = String::from_utf8(output).unwrap();
        assert!(csv_str.contains("a,b,c"));
    }
}

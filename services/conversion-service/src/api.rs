use crate::config::Config;
use crate::errors::ApiError;
use crate::json_to_csv::convert_json_to_csv;
use crate::json_to_parquet::convert_json_to_parquet;
use crate::storage::{generate_csv_filename, generate_parquet_filename, get_output_path};
use axum::{
    body::Body,
    extract::{Multipart, State},
    http::{header, StatusCode},
    response::{IntoResponse, Response},
    Json,
};
use parquet::basic::Compression;
use serde::Serialize;
use std::sync::Arc;
use tokio::fs::File;
use tokio::io::{AsyncWriteExt, BufWriter};
use utoipa::ToSchema;

#[derive(Clone)]
pub struct AppState {
    pub config: Config,
}

impl AppState {
    pub fn new(config: Config) -> Arc<Self> {
        Arc::new(Self { config })
    }
}

#[derive(Serialize, ToSchema)]
pub struct ConversionResponse {
    pub output_path: Option<String>,
    pub record_count: usize,
    pub duration_ms: u128,
    pub format: String,
}

#[derive(Serialize, ToSchema)]
pub struct ErrorResponse {
    pub error: String,
    pub message: String,
}

#[derive(Serialize)]
pub struct HealthResponse {
    pub status: String,
    pub service: String,
    pub version: String,
}

/// Health check endpoint
#[utoipa::path(
    get,
    path = "/health",
    responses(
        (status = 200, description = "Service is healthy", body = HealthResponse)
    )
)]
pub async fn health_check() -> Json<HealthResponse> {
    Json(HealthResponse {
        status: "healthy".to_string(),
        service: "json-conversion-service".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
    })
}

/// Convert JSON file to CSV
#[utoipa::path(
    post,
    path = "/convert/json-to-csv",
    request_body(content = String, content_type = "multipart/form-data"),
    responses(
        (status = 200, description = "Conversion successful", body = ConversionResponse),
        (status = 400, description = "Bad request", body = ErrorResponse)
    )
)]
pub async fn convert_json_to_csv_endpoint(
    State(state): State<Arc<AppState>>,
    mut multipart: Multipart,
) -> Result<Response, ApiError> {
    let start_time = std::time::Instant::now();

    let mut json_data: Option<Vec<u8>> = None;
    let mut array_path = "logs".to_string();
    let mut return_file = false;

    while let Some(field) = multipart
        .next_field()
        .await
        .map_err(|e| ApiError::InvalidRequest(e.to_string()))?
    {
        let name = field.name().unwrap_or("").to_string();

        match name.as_str() {
            "file" => {
                let data = field
                    .bytes()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
                json_data = Some(data.to_vec());
            }
            "array_path" => {
                array_path = field
                    .text()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
            }
            "return_file" => {
                let text = field
                    .text()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
                return_file = text.to_lowercase() == "true";
            }
            _ => {}
        }
    }

    let json_data = json_data
        .ok_or_else(|| ApiError::InvalidRequest("Missing 'file' field".to_string()))?;

    check_file_size(&json_data, &state)?;

    if return_file {
        let mut csv_buffer = Vec::new();
        let mut reader = json_data.as_slice();
        let record_count = convert_json_to_csv(&mut reader, &mut csv_buffer, &array_path).await?;

        let duration_ms = start_time.elapsed().as_millis();
        tracing::info!("Converted {} records to CSV in {} ms", record_count, duration_ms);

        Ok(Response::builder()
            .status(StatusCode::OK)
            .header(header::CONTENT_TYPE, "text/csv")
            .header(
                header::CONTENT_DISPOSITION,
                "attachment; filename=\"converted.csv\"",
            )
            .body(Body::from(csv_buffer))
            .unwrap())
    } else {
        let filename = generate_csv_filename();
        let output_path = get_output_path(&state.config.output_dir, &filename);

        let file = File::create(&output_path).await?;
        let mut writer = BufWriter::new(file);

        let mut csv_buffer = Vec::new();
        let mut reader = json_data.as_slice();
        let record_count = convert_json_to_csv(&mut reader, &mut csv_buffer, &array_path).await?;

        writer.write_all(&csv_buffer).await?;
        writer.flush().await?;

        let duration_ms = start_time.elapsed().as_millis();
        tracing::info!(
            "Converted {} records to CSV in {} ms (saved to {})",
            record_count,
            duration_ms,
            output_path.display()
        );

        Ok(Json(ConversionResponse {
            output_path: Some(output_path.to_string_lossy().to_string()),
            record_count,
            duration_ms,
            format: "CSV".to_string(),
        })
        .into_response())
    }
}

/// Convert JSON file to Parquet
#[utoipa::path(
    post,
    path = "/convert/json-to-parquet",
    request_body(content = String, content_type = "multipart/form-data"),
    responses(
        (status = 200, description = "Conversion successful", body = ConversionResponse),
        (status = 400, description = "Bad request", body = ErrorResponse)
    )
)]
pub async fn convert_json_to_parquet_endpoint(
    State(state): State<Arc<AppState>>,
    mut multipart: Multipart,
) -> Result<Response, ApiError> {
    let start_time = std::time::Instant::now();

    let mut json_data: Option<Vec<u8>> = None;
    let mut array_path = "logs".to_string();
    let mut return_file = false;
    let mut compression = "SNAPPY".to_string();

    while let Some(field) = multipart
        .next_field()
        .await
        .map_err(|e| ApiError::InvalidRequest(e.to_string()))?
    {
        let name = field.name().unwrap_or("").to_string();

        match name.as_str() {
            "file" => {
                let data = field
                    .bytes()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
                json_data = Some(data.to_vec());
            }
            "array_path" => {
                array_path = field
                    .text()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
            }
            "return_file" => {
                let text = field
                    .text()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
                return_file = text.to_lowercase() == "true";
            }
            "compression" => {
                compression = field
                    .text()
                    .await
                    .map_err(|e| ApiError::InvalidRequest(e.to_string()))?;
            }
            _ => {}
        }
    }

    let json_data = json_data
        .ok_or_else(|| ApiError::InvalidRequest("Missing 'file' field".to_string()))?;

    check_file_size(&json_data, &state)?;

    let compression_type = parse_compression(&compression)?;

    let mut reader = json_data.as_slice();
    let (parquet_buffer, record_count) = convert_json_to_parquet(
        &mut reader,
        &array_path,
        compression_type,
    )
    .await?;

    let duration_ms = start_time.elapsed().as_millis();

    if return_file {
        tracing::info!(
            "Converted {} records to Parquet in {} ms (streaming response)",
            record_count,
            duration_ms
        );

        Ok(Response::builder()
            .status(StatusCode::OK)
            .header(header::CONTENT_TYPE, "application/octet-stream")
            .header(
                header::CONTENT_DISPOSITION,
                "attachment; filename=\"converted.parquet\"",
            )
            .body(Body::from(parquet_buffer))
            .unwrap())
    } else {
        let filename = generate_parquet_filename();
        let output_path = get_output_path(&state.config.output_dir, &filename);

        let file = File::create(&output_path).await?;
        let mut writer = BufWriter::new(file);

        writer.write_all(&parquet_buffer).await?;
        writer.flush().await?;

        tracing::info!(
            "Converted {} records to Parquet in {} ms (saved to {})",
            record_count,
            duration_ms,
            output_path.display()
        );

        Ok(Json(ConversionResponse {
            output_path: Some(output_path.to_string_lossy().to_string()),
            record_count,
            duration_ms,
            format: "Parquet".to_string(),
        })
        .into_response())
    }
}

fn check_file_size(data: &[u8], state: &Arc<AppState>) -> Result<(), ApiError> {
    let file_size_mb = data.len() as u64 / (1024 * 1024);
    if file_size_mb > state.config.max_file_size_mb {
        return Err(ApiError::FileTooLarge(
            file_size_mb,
            state.config.max_file_size_mb,
        ));
    }
    Ok(())
}

fn parse_compression(compression: &str) -> Result<Compression, ApiError> {
    match compression.to_uppercase().as_str() {
        "UNCOMPRESSED" => Ok(Compression::UNCOMPRESSED),
        "SNAPPY" => Ok(Compression::SNAPPY),
        "GZIP" => Ok(Compression::GZIP(Default::default())),
        "LZO" => Ok(Compression::LZO),
        "BROTLI" => Ok(Compression::BROTLI(Default::default())),
        "LZ4" => Ok(Compression::LZ4),
        "ZSTD" => Ok(Compression::ZSTD(Default::default())),
        _ => Err(ApiError::InvalidRequest(format!(
            "Invalid compression type: {}. Supported: UNCOMPRESSED, SNAPPY, GZIP, LZO, BROTLI, LZ4, ZSTD",
            compression
        ))),
    }
}


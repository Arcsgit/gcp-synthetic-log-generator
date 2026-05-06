use axum::{
    http::StatusCode,
    response::{IntoResponse, Response},
    Json,
};
use serde::Serialize;
use thiserror::Error;

#[derive(Error, Debug)]
pub enum ApiError {
    #[error("Invalid request: {0}")]
    InvalidRequest(String),

    #[error("File too large: {0} MB (max: {1} MB)")]
    FileTooLarge(u64, u64),

    #[error("JSON parsing error: {0}")]
    JsonParseError(String),

    #[error("CSV writing error: {0}")]
    CsvWriteError(String),

    #[error("IO error: {0}")]
    IoError(String),

    #[error("Array path not found: {0}")]
    ArrayPathNotFound(String),

    #[error("Internal server error: {0}")]
    InternalError(String),
}

#[derive(Serialize)]
pub struct ErrorResponse {
    pub error: String,
    pub message: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub details: Option<String>,
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, error_type, message, details) = match self {
            ApiError::InvalidRequest(msg) => {
                (StatusCode::BAD_REQUEST, "InvalidRequest", msg, None)
            }
            ApiError::FileTooLarge(actual, max) => (
                StatusCode::PAYLOAD_TOO_LARGE,
                "FileTooLarge",
                format!("File size {} MB exceeds maximum {} MB", actual, max),
                None,
            ),
            ApiError::JsonParseError(msg) => {
                (StatusCode::BAD_REQUEST, "JsonParseError", "Invalid JSON format".to_string(), Some(msg))
            }
            ApiError::CsvWriteError(msg) => {
                (StatusCode::INTERNAL_SERVER_ERROR, "CsvWriteError", "CSV writing failed".to_string(), Some(msg))
            }
            ApiError::IoError(msg) => {
                (StatusCode::INTERNAL_SERVER_ERROR, "IoError", "File operation failed".to_string(), Some(msg))
            }
            ApiError::ArrayPathNotFound(path) => (
                StatusCode::BAD_REQUEST,
                "ArrayPathNotFound",
                format!("Array path '{}' not found in JSON", path),
                None,
            ),
            ApiError::InternalError(msg) => {
                (StatusCode::INTERNAL_SERVER_ERROR, "InternalError", "Internal server error".to_string(), Some(msg))
            }
        };

        let body = Json(ErrorResponse {
            error: error_type.to_string(),
            message,
            details,
        });

        (status, body).into_response()
    }
}

impl From<std::io::Error> for ApiError {
    fn from(err: std::io::Error) -> Self {
        ApiError::IoError(err.to_string())
    }
}

impl From<serde_json::Error> for ApiError {
    fn from(err: serde_json::Error) -> Self {
        ApiError::JsonParseError(err.to_string())
    }
}

impl From<csv::Error> for ApiError {
    fn from(err: csv::Error) -> Self {
        ApiError::CsvWriteError(err.to_string())
    }
}

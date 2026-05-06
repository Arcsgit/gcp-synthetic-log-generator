use std::path::PathBuf;
use uuid::Uuid;

/// Generate unique filename for CSV output
pub fn generate_csv_filename() -> String {
    format!("{}.csv", Uuid::new_v4())
}

/// Generate unique filename for Parquet output
pub fn generate_parquet_filename() -> String {
    format!("{}.parquet", Uuid::new_v4())
}

/// Get full path for output file
pub fn get_output_path(output_dir: &str, filename: &str) -> PathBuf {
    PathBuf::from(output_dir).join(filename)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_generate_csv_filename() {
        let filename = generate_csv_filename();
        assert!(filename.ends_with(".csv"));
        assert_eq!(filename.len(), 41);
    }

    #[test]
    fn test_generate_parquet_filename() {
        let filename = generate_parquet_filename();
        assert!(filename.ends_with(".parquet"));
        assert_eq!(filename.len(), 45);
    }

    #[test]
    fn test_get_output_path() {
        let path = get_output_path("/tmp", "test.csv");
        assert_eq!(path.to_str().unwrap(), "/tmp/test.csv");
    }
}

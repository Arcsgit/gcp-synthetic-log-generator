"""
Cloud Storage data generator for realistic bucket/object names and metadata.
"""

import random
from typing import Optional
from datetime import datetime


class CloudStorageDataGenerator:
    """Generates realistic Cloud Storage bucket, object, and error data."""

    BUCKET_PREFIXES = [
        "data-lake", "analytics", "backup", "archive", "logs",
        "ml-models", "datasets", "reports", "exports", "imports",
        "raw-data", "processed-data", "staging", "production", "development"
    ]

    BUCKET_SUFFIXES = [
        "prod", "dev", "staging", "test", "us", "eu", "asia",
        "v1", "v2", "2024", "2025", "2026"
    ]

    OBJECT_FOLDERS = [
        "users", "customers", "orders", "transactions", "events",
        "logs", "metrics", "backups", "exports", "reports",
        "models", "datasets", "images", "videos", "documents"
    ]

    FILE_EXTENSIONS = {
        "data": [".csv", ".json", ".parquet", ".avro", ".orc"],
        "logs": [".log", ".txt", ".json"],
        "images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"],
        "videos": [".mp4", ".webm", ".mov", ".avi"],
        "documents": [".pdf", ".docx", ".xlsx", ".pptx"],
        "archives": [".zip", ".tar.gz", ".7z"],
        "code": [".py", ".js", ".java", ".go", ".rs"]
    }

    CONTENT_TYPES = {
        ".csv": "text/csv",
        ".json": "application/json",
        ".parquet": "application/octet-stream",
        ".avro": "application/avro",
        ".orc": "application/octet-stream",
        ".log": "text/plain",
        ".txt": "text/plain",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".pdf": "application/pdf",
        ".zip": "application/zip",
        ".tar.gz": "application/gzip",
        ".py": "text/x-python",
        ".js": "text/javascript"
    }

    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    def generate_bucket_name(self, project_id: str) -> str:
        """Generate a realistic bucket name for the given project."""
        prefix = random.choice(self.BUCKET_PREFIXES)
        suffix = random.choice(self.BUCKET_SUFFIXES)

        if random.random() < 0.5:
            # Include project id
            return f"{prefix}-{project_id}-{suffix}"
        return f"{prefix}-{suffix}"

    def generate_object_path(self, file_type: str = "data") -> str:
        """Generate a realistic object path (folders + filename)."""
        folder = random.choice(self.OBJECT_FOLDERS)
        year = random.randint(2023, 2026)
        month = f"{random.randint(1, 12):02d}"
        day = f"{random.randint(1, 28):02d}"

        extensions = self.FILE_EXTENSIONS.get(file_type, self.FILE_EXTENSIONS["data"])
        extension = random.choice(extensions)

        filename_candidates = [
            f"{folder}_{year}{month}{day}{extension}",
            f"{folder}_{random.randint(1000, 9999)}{extension}",
            f"export_{year}_{month}_{day}{extension}",
            f"backup_{year}{month}{day}_{random.randint(0, 23):02d}{extension}",
        ]
        filename = random.choice(filename_candidates)

        path_patterns = [
            f"{folder}/{year}/{month}/{day}/{filename}",
            f"{folder}/{year}/{month}/{filename}",
            f"{folder}/{filename}",
            f"data/{year}/{month}/{filename}"
        ]
        return random.choice(path_patterns)

    def generate_object_size(self) -> int:
        """Generate realistic object size in bytes."""
        size_ranges = [
            (1024, 10 * 1024),                   # 1KB - 10KB
            (10 * 1024, 1024 * 1024),            # 10KB - 1MB
            (1024 * 1024, 100 * 1024 * 1024),    # 1MB - 100MB
            (100 * 1024 * 1024, 1024**3)         # 100MB - 1GB
        ]
        weights = [40, 35, 20, 5]
        low, high = random.choices(size_ranges, weights=weights)[0]
        return random.randint(low, high)

    def get_content_type(self, object_path: str) -> str:
        """Infer content type from object extension."""
        ext = ""
        if "." in object_path:
            # Support .tar.gz etc.
            for known_ext in sorted(self.CONTENT_TYPES.keys(), key=len, reverse=True):
                if object_path.endswith(known_ext):
                    ext = known_ext
                    break
        return self.CONTENT_TYPES.get(ext, "application/octet-stream")

    def generate_storage_class(self) -> str:
        """Generate storage class."""
        classes = ["STANDARD", "NEARLINE", "COLDLINE", "ARCHIVE"]
        weights = [60, 20, 15, 5]
        return random.choices(classes, weights=weights)[0]

    def generate_etag(self) -> str:
        """Generate ETag (simulated MD5-like hex)."""
        import hashlib
        random_data = f"{random.random()}-{datetime.utcnow().timestamp()}".encode("utf-8")
        return hashlib.md5(random_data).hexdigest()

    def generate_generation_id(self) -> str:
        """Generate object generation ID (timestamp-ish)."""
        base = int(datetime.utcnow().timestamp() * 1_000_000)
        offset = random.randint(-86_400_000_000, 0)  # up to 24h back
        return str(base + offset)

    def generate_metageneration_id(self) -> int:
        """Generate metadata generation ID."""
        return random.randint(1, 10)

    def should_fail(self, error_rate: float = 0.05) -> bool:
        """Randomly decide if an operation should fail."""
        return random.random() < error_rate

    def generate_error_reason(self) -> str:
        """Generate a realistic error reason for access failures."""
        errors = [
            "Caller does not have storage.objects.get access to the Google Cloud Storage object.",
            "Caller does not have storage.objects.create access to the Google Cloud Storage object.",
            "Caller does not have storage.objects.delete access to the Google Cloud Storage object.",
            "Bucket does not exist.",
            "Object does not exist.",
            "Permission denied on bucket.",
            "The project exceeded its storage quota.",
            "The object size exceeds the maximum allowed size.",
            "Requester pays bucket but user project not provided."
        ]
        return random.choice(errors)

"""
CLI commands for generating BigQuery audit logs.

Usage:
    python -m app.cli.generate query --count 100 --output logs.jsonl
    python -m app.cli.generate mixed --count 1000 --days 7 --output weekly_logs.jsonl
"""

import argparse
from datetime import datetime
import sys

from app.api.log_generator_api import LogGeneratorAPI


def generate_query_logs(args):
    """Generate query logs"""
    api = LogGeneratorAPI(project_id=args.project, seed=args.seed)

    print(f"🔄 Generating {args.count} query logs...")

    logs = api.generate_query_logs(
        count=args.count,
        query_type=args.query_type,
        complexity=args.complexity,
        time_range_hours=args.hours,
        cache_hit_rate=args.cache_rate,
        failure_rate=args.failure_rate
    )

    api.export_to_file(logs, args.output, format=args.format)

    print(f"✅ Generated {len(logs)} log entries")
    print(f"   - Query type: {args.query_type}")
    print(f"   - Complexity: {args.complexity}")
    print(f"   - Time range: {args.hours} hours")


def generate_load_logs(args):
    """Generate load logs"""
    api = LogGeneratorAPI(project_id=args.project, seed=args.seed)

    print(f"🔄 Generating {args.count} load logs...")

    logs = api.generate_load_logs(
        count=args.count,
        source_format=args.source_format,
        time_range_hours=args.hours
    )

    api.export_to_file(logs, args.output, format=args.format)

    print(f"✅ Generated {len(logs)} log entries")


def generate_extract_logs(args):
    """Generate extract logs"""
    api = LogGeneratorAPI(project_id=args.project, seed=args.seed)

    print(f"🔄 Generating {args.count} extract logs...")

    logs = api.generate_extract_logs(
        count=args.count,
        destination_format=args.dest_format,
        time_range_hours=args.hours
    )

    api.export_to_file(logs, args.output, format=args.format)

    print(f"✅ Generated {len(logs)} log entries")


def generate_mixed_logs(args):
    """Generate mixed logs"""
    api = LogGeneratorAPI(project_id=args.project, seed=args.seed)

    if args.days:
        print(f"🔄 Generating {args.days} days of logs ({args.count} per day)...")
        logs = api.generate_time_series(
            days=args.days,
            logs_per_day=args.count
        )
    else:
        print(f"🔄 Generating {args.count} mixed logs...")
        logs = api.generate_mixed_logs(
            total_count=args.count,
            time_range_hours=args.hours
        )

    api.export_to_file(logs, args.output, format=args.format)

    print(f"✅ Generated {len(logs)} log entries")

    # Show breakdown
    operation_counts = {}
    for log in logs:
        method = log['protoPayload'].get('methodName', 'unknown')
        operation_counts[method] = operation_counts.get(method, 0) + 1

    print(f"\n📊 Breakdown:")
    for method, count in sorted(operation_counts.items()):
        print(f"   - {method}: {count}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Generate synthetic BigQuery audit logs"
    )

    # Global arguments
    parser.add_argument(
        '--project',
        type=str,
        default='my-gcp-project',
        help='GCP project ID'
    )
    parser.add_argument(
        '--seed',
        type=int,
        help='Random seed for reproducibility'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output.jsonl',
        help='Output file path'
    )
    parser.add_argument(
        '--format',
        type=str,
        choices=['jsonl', 'json'],
        default='jsonl',
        help='Output format'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Query command
    query_parser = subparsers.add_parser('query', help='Generate query logs')
    query_parser.add_argument('--count', type=int, default=10, help='Number of logs')
    query_parser.add_argument(
        '--query-type',
        type=str,
        choices=['analytics', 'etl', 'ml', 'reporting'],
        default='analytics',
        help='Type of queries'
    )
    query_parser.add_argument(
        '--complexity',
        type=str,
        choices=['simple', 'medium', 'complex'],
        default='medium',
        help='Query complexity'
    )
    query_parser.add_argument('--hours', type=int, default=24, help='Time range in hours')
    query_parser.add_argument('--cache-rate', type=float, default=0.15, help='Cache hit rate')
    query_parser.add_argument('--failure-rate', type=float, default=0.05, help='Failure rate')
    query_parser.set_defaults(func=generate_query_logs)

    # Load command
    load_parser = subparsers.add_parser('load', help='Generate load logs')
    load_parser.add_argument('--count', type=int, default=10, help='Number of logs')
    load_parser.add_argument(
        '--source-format',
        type=str,
        choices=['CSV', 'JSON', 'AVRO', 'PARQUET'],
        default='CSV',
        help='Source file format'
    )
    load_parser.add_argument('--hours', type=int, default=24, help='Time range in hours')
    load_parser.set_defaults(func=generate_load_logs)

    # Extract command
    extract_parser = subparsers.add_parser('extract', help='Generate extract logs')
    extract_parser.add_argument('--count', type=int, default=10, help='Number of logs')
    extract_parser.add_argument(
        '--dest-format',
        type=str,
        choices=['CSV', 'JSON', 'AVRO', 'PARQUET'],
        default='CSV',
        help='Destination file format'
    )
    extract_parser.add_argument('--hours', type=int, default=24, help='Time range in hours')
    extract_parser.set_defaults(func=generate_extract_logs)

    # Mixed command
    mixed_parser = subparsers.add_parser('mixed', help='Generate mixed logs')
    mixed_parser.add_argument('--count', type=int, default=100, help='Number of logs')
    mixed_parser.add_argument('--hours', type=int, default=24, help='Time range in hours')
    mixed_parser.add_argument('--days', type=int, help='Generate time series (N days)')
    mixed_parser.set_defaults(func=generate_mixed_logs)

    # Parse arguments
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Execute command
    args.func(args)


if __name__ == '__main__':
    main()

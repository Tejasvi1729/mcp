"""Command-line interface: initialize, ingest, search, and delete sources."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .docker_control import QdrantContainer
from .loaders import SUPPORTED_EXTENSIONS
from .pipeline import RAGPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag",
        description="Local semantic chunking and Qdrant BM25+dense hybrid retrieval.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("start", help="Start the Qdrant container and leave it running.")
    subparsers.add_parser("stop", help="Stop the Qdrant container; preserve its data volume.")
    subparsers.add_parser("init", help="Start Qdrant and create the collection and indexes.")

    ingest_parser = subparsers.add_parser("ingest", help="Ingest one file or a directory.")
    ingest_parser.add_argument("path", type=Path)
    ingest_parser.add_argument(
        "--non-recursive", action="store_true", help="Only read files directly inside a directory."
    )

    search_parser = subparsers.add_parser("search", help="Run hybrid BM25+dense retrieval.")
    search_parser.add_argument("query")
    search_parser.add_argument("--top-k", type=int, default=None)
    search_parser.add_argument("--source", type=Path, help="Restrict results to one exact source file.")
    search_parser.add_argument("--content-type", help="Filter by extension, such as pdf or md.")

    delete_parser = subparsers.add_parser("delete", help="Delete all indexed chunks for one source file.")
    delete_parser.add_argument("path", type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    pipeline: RAGPipeline | None = None
    try:
        qdrant = QdrantContainer()
        if args.command == "stop":
            qdrant.stop()
            return 0
        qdrant.ensure_running()
        if args.command == "start":
            return 0

        pipeline = RAGPipeline()
        if args.command == "init":
            pipeline.initialize()
            print("Qdrant collection and payload indexes are ready.")
        elif args.command == "ingest":
            files = pipeline.ingest_path(args.path, recursive=not args.non_recursive)
            for result in files:
                print(f"{result.source_path}: {result.chunks_written} chunks indexed")
            print(f"Ingested {len(files)} supported file(s). Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        elif args.command == "search":
            results = pipeline.retrieve(
                args.query,
                top_k=args.top_k,
                source_path=str(args.source.resolve()) if args.source else None,
                content_type=args.content_type,
            )
            if not results:
                print("No matching chunks found.")
            for rank, result in enumerate(results, start=1):
                location = result.section_or_symbol or f"chunk {result.chunk_index}"
                print(f"\n{rank}. {result.source_path} — {location} (RRF score {result.score:.4f})")
                print(result.text)
        elif args.command == "delete":
            pipeline.delete_file(args.path)
            print(f"Deleted indexed chunks for {args.path.resolve()}")
        return 0
    except Exception as error:
        print(f"RAG command failed: {error}", file=sys.stderr)
        return 1
    finally:
        if pipeline is not None:
            pipeline.close()


if __name__ == "__main__":
    raise SystemExit(main())


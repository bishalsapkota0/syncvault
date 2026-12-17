# SyncVault

A self-hosted file sync system built from scratch in C++17. The goal: keep a folder in sync across devices, like a personal Dropbox, while sending only the parts of a file that actually changed.

> 🚧 **Work in progress.** The local storage engine (chunking, dedup, upload, download) is done and tested. Client-server sync over the network is next. See the roadmap below.

## How it works

Every file goes through the same pipeline:

```
file → read in 64 KB scoops → rolling hash finds cut points → chunks → SHA-256 per chunk → stored once by hash
```

1. **Content-defined chunking.** A Rabin-Karp rolling hash slides a 48-byte window over every byte and cuts a chunk wherever the hash matches a pattern (`hash % 8192 == 0`), with a 2 KB minimum and 64 KB maximum. Chunks average about 8–10 KB.
2. **Fingerprinting.** Each chunk gets a SHA-256 hash (OpenSSL), which becomes its name.
3. **Content-addressed storage.** Each unique chunk is stored once, at `vault/chunks/<hash>`. A chunk that already exists is skipped, so repeated data is never stored twice.
4. **Recipes.** Each uploaded file gets a manifest at `vault/files/<name>.manifest`: the list of its chunk hashes in order. Whole files are never stored, only chunks and recipes.
5. **Download** reads the recipe top to bottom and appends each chunk to rebuild the original file.

### Why content-defined chunking?

With fixed-size chunks, inserting a single byte at the start of a file shifts every chunk boundary, so every chunk changes and the whole file has to be re-sent. Because SyncVault cuts by **content** instead of position, the cut points re-align right after an edit, and only the chunks near the change are new.

## Results

Measured on an Apple M4 (single-threaded, Release build):

| Test | Result |
|---|---|
| **Round trip** on a 546 MB file (~57,000 chunks) | Rebuilt file is byte-identical (matching SHA-256) |
| **Dedup on disk** (same 546 MB file) | 57,163 chunks → 55,413 stored; ~4 MB of repeated data stored once |
| **Re-upload** of the same file | 0 new chunks stored |
| **Shift test**: 5 bytes inserted at the start of a 5 MB file | Only **1 new chunk** out of ~500 (fixed-size chunking would change nearly all of them) |
| **Chunking throughput** (baseline, before optimization) | ~101 MB/s |

## Usage

### Build

Requires CMake, a C++17 compiler, and OpenSSL (`brew install cmake openssl` on macOS).

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
```

### Upload a file into the vault

```bash
./build/syncvault upload path/to/file
```

Example output:

```
stored  fe6a59ff0da0 (4580 bytes)
stored  b683e6475ced (3121 bytes)
Chunks stored: 2
Chunks skipped: 0
Bytes written: 7701
```

### Download (rebuild) a file from the vault

```bash
./build/syncvault download <name> <output>
```

### Verify the round trip

```bash
shasum -a 256 path/to/file <output>   # the two hashes should match
```

### Benchmark chunking speed

```bash
./build/bench path/to/large/file
```

## Project structure

```
src/
├── main.cpp              CLI: upload / download
├── bench.cpp             chunking throughput benchmark
└── common/
    ├── RollingHash.*     Rabin-Karp rolling hash over a 48-byte window
    ├── Chunker.*         content-defined chunking; streams each chunk to a callback
    ├── Hasher.*          SHA-256 via OpenSSL
    └── Dedup.*           duplicate chunk statistics
```

Chunks are streamed to a callback one at a time, so memory use stays constant no matter how large the file is.

## Roadmap

- [x] **Stage 1:** Content-defined chunking (Rabin-Karp) + SHA-256 fingerprints + benchmark
- [x] **Stage 2:** Local content-addressed vault: upload with dedup, recipes, download, round-trip tests
- [ ] **Stage 3:** TCP client and server: upload only the chunks the server is missing, download over the network, chunk integrity checks
- [ ] **Stage 4:** User accounts (Argon2 password hashing), PostgreSQL metadata, TLS
- [ ] **Stage 5:** Server thread pool, folder watcher for automatic sync
- [ ] **Stage 6:** Tests, CI, Docker, performance optimization

## Why I built this

To learn how real sync systems like Dropbox work underneath (chunking, deduplication, content-addressed storage, networking, and concurrency) by building one myself.
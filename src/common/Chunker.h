#pragma once
#include <string>
#include <vector>
#include <cstddef>
#include <filesystem>
#include<functional>
struct Chunk {
    std::string hashData;
    std::size_t chunkSize;
    std::size_t offset;  
};
using ChunkHandler = std::function<void(const Chunk&, const std::vector<char>&)>;
std::vector<Chunk> chunkFile(const std::filesystem::path& p,ChunkHandler onChunks);
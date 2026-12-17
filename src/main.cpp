#include <iostream>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include "common/Chunker.h"

namespace fs = std::filesystem;

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cout << "Usage: syncvault upload <file> | download <name> <output>\n";
        return 1;
    }
    std::string command = argv[1];
    std::size_t newChunks = 0;
         std::size_t skippedChunks = 0;
         std::size_t bytesWritten = 0;
    // ---------------------- UPLOAD --------------------
    if (command == "upload") {
        fs::path p = argv[2];
        if (!fs::exists(p)) {
            std::cout << "File does not exist: " << p << "\n";
            return 1;
        }

        fs::create_directories("vault/chunks");
        fs::create_directories("vault/files");
         
        auto onChunks = [&](const Chunk& c, const std::vector<char>& data) {
            auto chunkPath = fs::path("vault/chunks");
            chunkPath /= c.hashData;

            if (fs::exists(chunkPath)) {
                skippedChunks++;
                std::cout << "skipped " << c.hashData.substr(0, 12) << "\n";
                return;
            }

            std::ofstream out(chunkPath, std::ios::binary);
            out.write(data.data(), data.size());
            newChunks++;
            bytesWritten += data.size();
            std::cout << "stored  " << c.hashData.substr(0, 12)
                      << " (" << data.size() << " bytes)\n";
        };

        std::vector<Chunk> dataChunks = chunkFile(p, onChunks);

        fs::path recipePath = fs::path("vault/files") / (p.filename().string() + ".manifest");
        std::ofstream receipeFile(recipePath);
        for (const auto& chunk : dataChunks) {
            receipeFile << chunk.hashData << " " << chunk.chunkSize << " " << chunk.offset << "\n";
        }
         std::cout<<"Uploaded file: "<<argv[2]<<"\n";
    std::cout<<"Chunks stored: "<<newChunks<<"\n";
    std::cout<<"Chunks skipped: "<<skippedChunks<<"\n";
    std::cout<<"Bytes written: "<<bytesWritten<<"\n";
    }
   
    // ---------------------- DOWNLOAD --------------------
    else if (command == "download") {
        if (argc < 4) {
            std::cout << "Usage: syncvault download <name> <output>\n";
            return 1;
        }
        std::cout << "Downloading file: " << argv[2] << "\n";
        // today's todo dec-17 goes here
        std::string name = argv[2];
        fs::path outputPath = argv[3];
        fs::path receipePath = fs::path("vault/files") / (name + ".manifest");
        if(!fs::exists(receipePath)){
            std::cout << "No such File in the vault " << receipePath << "\n";
            return 1;
        }
        std::ifstream receipeFile(receipePath);
        std::ofstream outputFile(outputPath, std::ios::binary);
        std::string hash;
        std::size_t chunkSize, offset;
        while(receipeFile >> hash >> chunkSize >> offset){
            fs::path chunkPath = fs::path("vault/chunks") / hash;
            if(!fs::exists(chunkPath)){
                std::cout << "Missing chunk: " << hash << "\n";
                return 1;
            }
            std::ifstream chunkFile(chunkPath, std::ios::binary);
            std::vector<char> buffer(chunkSize);
            chunkFile.read(buffer.data(), chunkSize);
            outputFile.write(buffer.data(), chunkSize); 
        }
    }

    // ---------------------- INVALID COMMAND --------------------
    else {
        std::cout << "Invalid command: " << command << "\n";
        return 1;
    }

    return 0;
}
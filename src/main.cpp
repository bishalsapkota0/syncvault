#include <iostream>
#include <filesystem>
#include <unordered_map>
#include <vector>
#include "common/RollingHash.h"
#include "common/Hasher.h"
#include "common/Chunker.h"
#include<fstream>
namespace fs = std::filesystem;

int main(int argc, char* argv[]) {

    if(argc<3){
        std::cout<<"please provide a file path as argument"<<std::endl;
        return 1;
    }
    std::string command = argv[1];
    if(command != "upload"){
        std::cout<<"Unknown command: Pleaes upload your file with upload command"<<command<<std::endl;
        return 1;
    }
    fs::path p = argv[2];
    if(!fs::exists(p)){
        std::cout<<"File does not exist: "<<p<<std::endl;
        return 1;
    }
    
    std::cout << "absolute path: " << fs::absolute(p) << std::endl;
    fs::create_directories("vault/chunks");
    fs::create_directories("vault/files");
    // lambda: save each chunk into vault/chunks/<hash>
auto onChunks = [](const Chunk& c, const std::vector<char>& data) {
    auto chunkPath = fs::path("vault/chunks");
    std::string chunkName = c.hashData;
    chunkPath /= chunkName;

    // already stored → skip (dedup)
    if (fs::exists(chunkPath)) {
        std::cout << "skipped " << c.hashData.substr(0, 12) << "\n";
        return;
    }

    // new chunk → create its file and save the bytes
    std::ofstream out(chunkPath, std::ios::binary);
    out.write(data.data(), data.size());

    std::cout << "stored  " << c.hashData.substr(0, 12)
              << " (" << data.size() << " bytes)\n";
};
    std::vector<Chunk> dataChunks = chunkFile(p, onChunks);
    //lamda function to handle chunks
   fs::path recipePath = fs::path("vault/files") / (p.filename().string() + ".manifest");
   std::ofstream receipeFile(recipePath);
    for(const auto& chunk : dataChunks){
        receipeFile<<chunk.hashData<<" "<<chunk.chunkSize<<" "<<chunk.offset<<"\n";
    }
    receipeFile.close();
    return 0;
}
// Read-only installation metadata inspection. No runtime engine access.
#include <array>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#ifdef _WIN32
#include <windows.h>
#include <winver.h>
#endif

namespace fs = std::filesystem;

struct Report {
    bool present = false;
    bool readable = false;
    bool pe32 = false;
    std::uintmax_t bytes = 0;
    std::string version = "unavailable";
};

std::uint32_t little32(const unsigned char* p) {
    return std::uint32_t(p[0]) | (std::uint32_t(p[1]) << 8) |
        (std::uint32_t(p[2]) << 16) | (std::uint32_t(p[3]) << 24);
}

std::string file_version(const fs::path& path) {
#ifdef _WIN32
    DWORD ignored = 0;
    const DWORD size = GetFileVersionInfoSizeW(path.c_str(), &ignored);
    if (!size || size > 1024 * 1024) return "unavailable";
    std::vector<unsigned char> data(size);
    if (!GetFileVersionInfoW(path.c_str(), 0, size, data.data())) return "unavailable";
    void* ptr = nullptr;
    UINT length = 0;
    if (!VerQueryValueW(data.data(), L"\\", &ptr, &length) ||
        length < sizeof(VS_FIXEDFILEINFO) || !ptr) return "unavailable";
    const auto* v = static_cast<const VS_FIXEDFILEINFO*>(ptr);
    if (v->dwSignature != 0xFEEF04BD) return "unavailable";
    return std::to_string(HIWORD(v->dwFileVersionMS)) + "." +
        std::to_string(LOWORD(v->dwFileVersionMS)) + "." +
        std::to_string(HIWORD(v->dwFileVersionLS)) + "." +
        std::to_string(LOWORD(v->dwFileVersionLS));
#else
    (void)path;
    return "unavailable";
#endif
}

Report inspect(const fs::path& path) {
    Report report;
    std::error_code ec;
    report.present = fs::is_regular_file(path, ec);
    if (ec || !report.present) return report;
    report.bytes = fs::file_size(path, ec);
    if (ec) { report.bytes = 0; return report; }
    std::ifstream input(path, std::ios::binary);
    report.readable = bool(input);
    if (!report.readable) return report;
    std::array<unsigned char, 64> dos{};
    if (!input.read(reinterpret_cast<char*>(dos.data()), dos.size()) ||
        dos[0] != 'M' || dos[1] != 'Z') return report;
    const auto offset = little32(dos.data() + 60);
    if (offset < 64 || report.bytes < 26 ||
        std::uintmax_t(offset) > report.bytes - 26) return report;
    input.seekg(offset);
    std::array<unsigned char, 26> pe{};
    if (!input.read(reinterpret_cast<char*>(pe.data()), pe.size())) return report;
    report.pe32 = pe[0]=='P' && pe[1]=='E' && !pe[2] && !pe[3] &&
        pe[4]==0x4c && pe[5]==0x01 && pe[24]==0x0b && pe[25]==0x01 &&
        (unsigned(pe[20]) | (unsigned(pe[21]) << 8)) >= 2;
    if (report.pe32) report.version = file_version(path);
    return report;
}

void print(const char* label, const Report& report) {
    std::cout << label << ": " << (report.present ? "found" : "missing") << '\n'
        << "  readable: " << (report.readable ? "yes" : "no") << '\n'
        << "  bytes: " << report.bytes << '\n'
        << "  x86 PE32 header: " << (report.pe32 ? "detected" : "not detected") << '\n'
        << "  file version resource: " << report.version << '\n';
}

int self_test() {
    // All fixtures are synthetic, not game executables.
    std::error_code ec;
    auto dir = fs::temp_directory_path(ec);
    if (ec) return 1;
    dir /= "cod4t-probe-" + std::to_string(
        std::chrono::steady_clock::now().time_since_epoch().count());
    if (!fs::create_directory(dir, ec) || ec) return 1;
    struct Cleanup {
        fs::path dir;
        ~Cleanup() { std::error_code error; fs::remove_all(dir, error); }
    } cleanup{dir};
    if (inspect(dir / "missing.exe").present) return 1;
    auto invalid = dir / "invalid.exe";
    { std::ofstream out(invalid, std::ios::binary); out << "not a PE"; }
    auto bad = inspect(invalid);
    if (!bad.present || !bad.readable || bad.pe32) return 1;
    std::array<unsigned char, 128> fixture{};
    fixture[0]='M'; fixture[1]='Z'; fixture[60]=64;
    fixture[64]='P'; fixture[65]='E'; fixture[68]=0x4c;
    fixture[69]=0x01; fixture[84]=2;
    fixture[88]=0x0b; fixture[89]=0x01;
    auto synthetic = dir / "synthetic.exe";
    { std::ofstream out(synthetic, std::ios::binary);
      out.write(reinterpret_cast<const char*>(fixture.data()), fixture.size()); }
    if (!inspect(synthetic).pe32) return 1;
    fixture[60]=250;
    { std::ofstream out(synthetic, std::ios::binary | std::ios::trunc);
      out.write(reinterpret_cast<const char*>(fixture.data()), fixture.size()); }
    if (inspect(synthetic).pe32) return 1;
    std::cout << "Synthetic fixture checks passed.\n";
    return 0;
}

void print_json_file(const char* name, const Report& r) {
    std::cout << "{\"name\":\"" << name << "\",\"present\":" << (r.present ? "true" : "false")
        << ",\"readable\":" << (r.readable ? "true" : "false")
        << ",\"pe32\":" << (r.pe32 ? "true" : "false")
        << ",\"bytes\":" << r.bytes << ",\"file_version\":\"" << r.version << "\"}";
}

int bridge_scan(const fs::path& dir) {
    std::error_code ec;
    if (!fs::is_directory(dir, ec) || ec) return 2;
    const auto sp = inspect(dir / "iw3sp.exe");
    const auto mp = inspect(dir / "iw3mp.exe");
    std::cout << "{\"schema\":1,\"version\":\"2.2.0\",\"runtime_compatibility\":\"unverified\",\"files\":[";
    print_json_file("iw3sp.exe", sp);
    std::cout << ',';
    print_json_file("iw3mp.exe", mp);
    std::cout << "]}\n";
    return 0;
}

int run(const fs::path& dir) {
    if (dir == fs::path("--bridge-info")) {
        std::cout << "{\"schema\":1,\"version\":\"2.2.0\",\"capability\":\"installation_metadata\"}\n";
        return 0;
    }
    if (dir == fs::path("--self-test")) return self_test();
    std::error_code ec;
    if (!fs::is_directory(dir, ec) || ec) {
        std::cerr << "Installation directory does not exist or is inaccessible.\n";
        return 2;
    }
    std::cout << "COD4T 2.2.0 | read-only installation probe\n";
    const auto sp = inspect(dir / "iw3sp.exe");
    const auto mp = inspect(dir / "iw3mp.exe");
    print("iw3sp.exe", sp);
    print("iw3mp.exe", mp);
    std::cout << "Engine compatibility: UNVERIFIED\n"
        << "This inspection does not establish game identity or runtime compatibility.\n";
    return sp.present && sp.pe32 ? 0 : 3;
}

#ifdef _WIN32
int wmain(int argc, wchar_t** argv) {
#else
int main(int argc, char** argv) {
#endif
    if (argc == 3 && fs::path(argv[1]) == fs::path("--json")) {
        try { return bridge_scan(fs::path(argv[2])); }
        catch (const std::exception&) { return 2; }
    }
    if (argc != 2) {
        std::cerr << "Usage: cod4t_probe <installation-directory> | --self-test | --bridge-info | --json <directory>\n";
        return 2;
    }
    try { return run(fs::path(argv[1])); }
    catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 2; }
}

// SPDX-License-Identifier: GPL-3.0-only
// Savepoint's isolated bridge to XValkyrie's upstream preflight library.
#include "launcher/launch.hpp"
#include <algorithm>
#include <cwctype>
#include <exception>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>

#if defined(_WIN32) && defined(SAVEPOINT_XV_EXPERIMENTAL_EXECUTION)
#include "host/files.hpp"
#include "runtime/console.hpp"
#endif

static bool is_title_manifest(const std::filesystem::path &path) {
    auto filename = path.filename().wstring();
    std::transform(filename.begin(), filename.end(), filename.begin(),
                   [](wchar_t c) { return static_cast<wchar_t>(std::towlower(c)); });
    return filename == L"appxmanifest.xml" || filename == L"microsoftgame.config";
}

static std::filesystem::path resolve_title_entry(const std::filesystem::path &path) {
    const auto entry = xv::title_executable(path);
    if (is_title_manifest(path)) {
        // A manifest must not redirect a reader or worker outside its title directory.
        const auto base = std::filesystem::canonical(path.parent_path());
        const auto resolved = std::filesystem::canonical(entry);
        const auto relative = std::filesystem::relative(resolved, base);
        if (relative.empty() || relative.is_absolute() || *relative.begin() == "..")
            throw std::runtime_error("Refusing an executable outside the title directory.");
    }
    return entry;
}

static int inspect(const std::filesystem::path &path, bool require_candidate = false) {
    try {
        if (is_title_manifest(path)) (void)resolve_title_entry(path);
        const auto result = xv::launch_title(path);
        std::cout << "XValkyrie preflight status: ";
        switch (result.status) {
        case xv::LaunchStatus::unreadable: std::cout << "unreadable"; break;
        case xv::LaunchStatus::invalid_image: std::cout << "invalid image"; break;
        case xv::LaunchStatus::wrong_machine: std::cout << "wrong architecture"; break;
        case xv::LaunchStatus::package_unsupported: std::cout << "package unsupported"; break;
        case xv::LaunchStatus::other_target: std::cout << "other target"; break;
        case xv::LaunchStatus::runtime_unavailable: std::cout << "runtime unavailable"; break;
        case xv::LaunchStatus::runnable: std::cout << "candidate (not tested)"; break;
        }
        std::cout << "\n" << result.detail << "\n";
        std::cout << "Preflight does not execute, decrypt, or validate a game.\n";
        if (require_candidate &&
            (result.status != xv::LaunchStatus::runnable || !result.target ||
             *result.target != xv::Target::durango)) {
            std::cerr << "Not an Xbox One execution candidate; no guest code ran.\n";
            return 2;
        }
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "XValkyrie preflight failed: " << e.what() << "\n";
        return 1;
    }
}


static int capabilities() {
#if defined(_WIN32) && defined(SAVEPOINT_XV_EXPERIMENTAL_EXECUTION)
    std::cout << "{\"protocol\":1,\"inspection\":true,\"preflight\":true,\"execution\":true,\"experimental\":true}\n";
#else
    std::cout << "{\"protocol\":1,\"inspection\":true,\"preflight\":true,\"execution\":false,\"experimental\":true}\n";
#endif
    return 0;
}

#if defined(_WIN32) && defined(SAVEPOINT_XV_EXPERIMENTAL_EXECUTION)
// Runs guest code in this worker process. This process is NOT a security sandbox.
static int experimental_run(const std::filesystem::path &path, const std::filesystem::path &storage) {
    try {
        const auto entry = resolve_title_entry(path);
        const auto bytes = xv::host::read_snapshot(entry, 256 * 1024 * 1024);
        const auto target = xv::runtime::title_target(bytes);
        if (!target || *target != xv::Target::durango) {
            std::cerr << "Refusing to run: the executable was not identified as Xbox One.\n";
            return 2;
        }
        std::filesystem::create_directories(storage / "saves");
        std::filesystem::create_directories(storage / "shader-cache");
        xv::runtime::ExecuteOptions options;
        options.save_directory = storage / "saves";
        options.shader_cache_directory = storage / "shader-cache";
        options.console.network_mode = xv::NetworkMode::offline;
        std::cerr << "Experimental XValkyrie runtime; guest code is not sandboxed.\n";
        const auto code = xv::runtime::execute(entry, bytes, xv::runtime::title_registry(bytes), options);
        std::cerr << "Xbox One runtime exit code: " << code << "\n";
        return static_cast<int>(code);
    } catch (const std::exception &e) {
        std::cerr << "Xbox One runtime failed: " << e.what() << "\n";
        return 1;
    }
}
#endif

#ifdef _WIN32
int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring(argv[1]) == L"capabilities") return capabilities();
    if (argc == 3 && std::wstring(argv[1]) == L"preflight")
        return inspect(std::filesystem::path(argv[2]), true);
#if defined(SAVEPOINT_XV_EXPERIMENTAL_EXECUTION)
    if (argc == 4 && std::wstring(argv[1]) == L"experimental-run")
        return experimental_run(std::filesystem::path(argv[2]), std::filesystem::path(argv[3]));
#endif
    if (argc != 3 || std::wstring(argv[1]) != L"inspect") {
        std::cerr << "Usage: savepoint-xvalkyrie-bridge inspect FILE\n";
        return 2;
    }
    return inspect(std::filesystem::path(argv[2]));
}
#else
int main(int argc, char **argv) {
    if (argc == 2 && std::string(argv[1]) == "capabilities") return capabilities();
    if (argc == 3 && std::string(argv[1]) == "preflight")
        return inspect(std::filesystem::path(argv[2]), true);
    if (argc != 3 || std::string(argv[1]) != "inspect") {
        std::cerr << "Usage: savepoint-xvalkyrie-bridge inspect FILE\n";
        return 2;
    }
    return inspect(std::filesystem::path(argv[2]));
}
#endif

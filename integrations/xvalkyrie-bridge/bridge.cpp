// SPDX-License-Identifier: GPL-3.0-only
// Savepoint's isolated bridge to XValkyrie's upstream preflight library.
#include "launcher/launch.hpp"
#include <exception>
#include <filesystem>
#include <iostream>
#include <string>

static int inspect(const std::filesystem::path &path) {
    try {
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
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "XValkyrie preflight failed: " << e.what() << "\n";
        return 1;
    }
}

#ifdef _WIN32
int wmain(int argc, wchar_t **argv) {
    if (argc != 3 || std::wstring(argv[1]) != L"inspect") {
        std::cerr << "Usage: savepoint-xvalkyrie-bridge inspect FILE\n";
        return 2;
    }
    return inspect(std::filesystem::path(argv[2]));
}
#else
int main(int argc, char **argv) {
    if (argc != 3 || std::string(argv[1]) != "inspect") {
        std::cerr << "Usage: savepoint-xvalkyrie-bridge inspect FILE\n";
        return 2;
    }
    return inspect(std::filesystem::path(argv[2]));
}
#endif

# Native foundation (0.3.0)

This version adds a standalone C++17 installation metadata probe, not an engine plugin. It does not launch the game, load its libraries, modify game files, inspect process memory, or establish runtime compatibility.

The user selects an installation directory. The probe checks for iw3sp.exe and iw3mp.exe, file size, readability, a minimal x86 PE32 header and Windows file-version resource when present. A positive header check is only an indicator; it is not proof of game authenticity or compatible engine behavior. Missing version metadata is reported as unavailable. There is no supported-version allowlist yet.

## Developer-only build (optional)

From a Visual Studio Developer Command Prompt with C++ tools and CMake installed:

```bat
cmake -S . -B build/native
cmake --build build/native --config Release
ctest --test-dir build/native -C Release --output-on-failure
build\native\Release\cod4t_probe.exe "C:\Games\Call of Duty 4"
```

With single-config generators the executable is normally directly under build/native. No release binary is provided. CTest uses synthetic fixtures and a missing-argument check, not copyrighted game files.

Exit codes: 0 = single-player file has expected basic PE header (or successful self-test); 1 = self-test failed; 2 = invalid argument/directory or exception; 3 = missing/unrecognized single-player file. Multiplayer is reported independently.

Next: validate the probe against a legally installed copy and document verified extension interfaces before any native runtime work.

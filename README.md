# שליטה במסך המגע · Touchscreen Control

A small native Windows utility to enable or disable one selected HID touchscreen. The ordinary launcher displays the verified device state through a single desktop/start-menu shortcut and updates matching taskbar pins. This repository contains the 4.0.0 runtime and the first **4.0.1 Inno Setup packaging candidate**.

## Installers and build

The GitHub Actions workflow first runs mocked Windows API tests on Linux, then compiles the native x64 and ARM64 programs and the standard Inno Setup wizard on Windows Server 2025. The artifact `Touchscreen-Control-installers` contains both EXE installers and SHA256SUMS.txt. A successful CI build verifies compilation, not physical touchscreen operation. No automatic public release is created.

Inno Setup owns the ordinary installer and uninstaller UI and the Apps & Features record. It replaces the previous custom GUI; it does not launch or bundle the previous installer. The Hebrew language uses the official Inno Setup translation. The installation-only maintenance payload streams embedded PowerShell to the system executable. It retains the existing device-specific registration and rollback logic, and is not used during ordinary toggling. The installation helper is transient; the removal helper is retained under Program Files only to restore the device and revoke tasks during the standard uninstaller.

- Windows 10 2004+ or Windows 11, x64 or ARM64, an interactive administrator account with a standard HID touchscreen; installation with alternate administrator credentials is rejected.
- Installation asks for UAC, then the ordinary wizard. There is no preliminary confirmation prompt. No user-selected or user-writable installation directory.
- One-time migration: uninstall the old custom EXE installation through Windows Settings first. This is deliberately not an automatic uninstall. The first Inno packaging revision supports same-build repair; a different maintenance hash requires removal before installation until versioned upgrades are verified on Windows.
- Use the **מסך מגע** shortcut. Uninstall **שליטה במסך המגע (Touchscreen Toggle)** through Windows Settings. The installer and uninstaller must use the account that owns the interactive desktop.

## Architecture and security boundary

The runtime is native Win32 with direct Config Manager calls (`CM_Enable_DevNode`, `CM_Disable_DevNode`), not a console executable. Two on-demand Task Scheduler tasks use the same interactive administrator account and Highest run level, with fixed executable/arguments and protected ACLs. The elevated entry checks the owner SID, protected configuration, exact device ID format and HID touchscreen usage before a mutation. The tasks are not a Windows service; there is no resident process, network access, telemetry, driver, power-policy change, or UAC bypass. One limited sign-in refresh task is retained. The same ordinary user can invoke the two fixed device operations; this is an unavoidable residual capability when avoiding a UAC prompt on every toggle. Elevated code and the installer are not independently audited or signed.

The maintenance operation can create/replace/revoke the named tasks and exact managed shortcut/asset files. It validates the selected hardware, keeps the protected install location, and uses the existing rollback. Uninstall attempts to enable the selected touchscreen before removing the application. If the device cannot be recovered, the operation reports failure and retains recovery data. No recursive deletion of arbitrary folders. Legacy cleanup is limited to the application's named tasks and known paths. Use a mouse and keyboard when testing actual device state changes.

## Source layout

- `Core/Source/`: native launcher and elevated worker, import definitions, compatibility manifest and native regression harnesses.
- `installer/device_configuration.ps1`: retained 4.0.0 device transaction source used by the build generator. This is an internal input, not an executable installer.
- `Core/*.ico`: approved aligned blue-ring icon assets.
- `installer/prepare.py`: builds both architectures from source, embeds the transactional maintenance payloads and writes their hashes. No old EXE is used.
- `installer/TouchscreenControl.iss`: standard Inno Setup installer definition.
- `.github/workflows/build.yml`: GitHub Actions build and verification.

## Build locally (developer instructions)

Requires Python 3, LLVM clang and lld-link in PATH, and Inno Setup 6.5+ with the bundled Hebrew translation on Windows. Use the workflow's Windows runner for compilation. The compiler version is printed; each runtime and maintenance binary is rebuilt twice and compared. The exact 4.0.0 binary from an earlier compiler is not a CI prerequisite.

```powershell
python installer/prepare.py
python installer/test_contract.py --generated
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DArch=x64 installer\TouchscreenControl.iss
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DArch=arm64 installer\TouchscreenControl.iss
```

Generated executables and payloads are excluded from version control. The legacy `Core/Source/build.py` can also rebuild native binaries with its `--output` option using the original LLVM 17.0.0 configuration; it is not the standard packaging entry point.

## Release gate

See `TESTING.md`. Do not label the packaging candidate a production release until installation, removal, rollback, energy saver and physical HID operation have been verified on real Windows systems. No license has been chosen by the project owner. Keep the initial repository private until licensing, security review and distribution policy have been decided.

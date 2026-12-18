# Verification and release gates

## Executed locally

The native test harnesses compile the actual C logic against mocked Windows APIs with sanitizers. They exercise 1,007 fixed device-worker checks, 500 scheduler flow cases, 34 process-dispatch cases, and 14 shortcut-notification cases (1,555 total). These tests do not execute Windows or change physical hardware.

`installer/prepare.py` cross-compiles both architectures twice and compares the generated runtime and maintenance binaries, with exact embedded payload verification. `installer/test_contract.py --generated` verifies source contracts, native GUI subsystem, architecture, manifests, hashes and embedded script bytes. Inno Setup itself and the Windows PowerShell parser are not available locally. GitHub Actions is configured to run the Windows compilation and parser checks.

## Mandatory Windows test matrix (not yet run)

1. Fresh install with energy saver on/off; UAC accepted/cancelled; reject alternate credentials; no standard HID touchscreen; multiple HID touchscreens; preexisting unrelated shortcut and unexpected install folder.
2. Migration from the custom installer: refuse until it has been explicitly removed; confirm one standard Apps & Features entry; repair the same build; refuse a different maintenance hash without changing existing tasks.
3. Verify protected Program Files ACLs, task principals, fixed arguments, no passwords or arbitrary command inputs, no write access for the non-elevated token. Try ordinary-user invocation and confirm only the selected hardware changes.
4. Real touchscreen toggles with energy saver on/off, AC and battery, both enabled/disabled start states, repeated rapid clicks, reboot, suspend/resume. No command window, UAC, service, or resident process during regular toggles. Verify actual hardware state, not merely icon color.
5. Desktop/start-menu shortcut and taskbar pin after moving, repinning, Explorer restart, new sign-in. Check that only the intended links are updated.
6. Uninstall while enabled and disabled; confirm device enabled, all three managed tasks removed, managed shortcut and registry record removed, no program files left except explicitly retained recovery data after a failure. Verify cancellation does not change the device. Simulate a missing/disconnected device, denied task deletion, locked files, packaging failure after configuration, and verify safe failure/rollback.
7. Run on supported Windows 10/11 x64 and ARM64 with actual hardware, record exact OS build and test results. Sign with the publisher's authentic code-signing identity, review elevated entry points and installer for security issues, and verify signature and installer hashes before a commercial release.

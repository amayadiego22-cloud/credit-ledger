# Credit Ledger offline installer

Own-source Windows Forms program, compiled with the Windows .NET Framework
C# compiler. No third-party installer runtime, network access, shell commands,
startup entries or downloaded dependencies. The verified 0.22.28 WOTMOD is an
embedded resource. The GUI subsystem avoids a console window.

Run `build.ps1` from Windows PowerShell with `-PayloadPath` and
`-ExpectedPayloadSha256` from the mod build receipt. The script verifies that
hash and that all entries use ZIP_STORED before compiling them into the
executable. By default it also runs engine and form checks against isolated fixtures. Use
`-SkipTests` to build without running those checks. Test builds are not
included in the public archive.

Discovery reads the Windows uninstall registry, Steam libraries and bounded
conventional game paths. When Steam and Wargaming Game Center clients are both
installed, the installer lists each by its launcher and folder, even if
they use the same realm and version. A Steam package folder can be selected
manually too. Installation
requires matching native realm, production ID, supported version, executable
location and active `paths.xml` mod path. XML external entities are prohibited.

Only `.wotmod` files whose `meta.xml` ID is exactly `local.credit_ledger` may
be replaced or removed. Unrecognized content at the intended filename stops
the operation. Newer versions stop downgrades. Reparse points are rejected.
Before writes, previous packages are backed up outside the game, their hashes
are verified and concurrent changes are checked again. Replacement uses a
same-directory staged file. On failure, changed package files are restored;
rollback failure reports the backup directory explicitly. A named mutex
prevents simultaneous installer operations. Player data is never read/written.

Limitations: unsigned executable; active version folder only; no background
updates; supports the explicit 2.4.1.0/2.4.1.1/2.4.2.0/2.4.2.1 NA/EU/ASIA contract.
New game versions need a reviewed compatibility update and rebuilt installer.
WGMods publication/approval of this executable is separate from mod approval.

# Collector

This .NET 8 x64 project uses a modified loader derived from Ravahn's Machina (GPL-3.0-or-later) and consumes Deucalion's data stream. See the upstream repositories and licenses in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). The collector is built separately and is not included as precompiled code in the Git repository.

Build: `dotnet build collector/src/Collector.csproj --configuration Release --output collector/bin` from the repository root.
Deucalion is obtained separately from its official 1.5.1 release, not redistributed here. No collector is started by the build step.

The source is in `src/`; local output and third-party DLLs go in `bin/` (ignored by Git).

# automation-tools: a Claude Code plugin

Delta DIADesigner and DIAScreen, QElectroTech and Open Industry Project tools for Claude: the `delta`, `atlantis`,
`qet` and `oip` MCP servers, the guides, the agent prompt cards and the scripts.

## Install (once)

Needs: Claude Code, Git, Python 3.11+ on PATH, the GitHub CLI, and an invite to this private repo.
For `qet`: the same QElectroTech build (0.200, with Scripts and live mode) in `C:\Program Files\QElectroTech`.

1. Sign in to GitHub so Claude can clone the private repo:
   ```powershell
   gh auth login --web --git-protocol https
   ```
   ```powershell
   gh auth setup-git
   ```
2. Add the plugin:
   ```powershell
   claude plugin marketplace add JoshuaGemanie/automation-tools
   ```
   ```powershell
   claude plugin install automation-tools@automation-tools
   ```
   It asks for **PLC targets**. Keep `sim=127.0.0.1:10002` or add your own PLC, e.g.
   `sim=127.0.0.1:10002,plc=192.168.0.10:502`. The real PLC is always read only.
3. Make the Python environment the servers run in. Run it from the plugin folder (`claude plugin list` shows where):
   ```powershell
   powershell -ExecutionPolicy Bypass -File setup.ps1
   ```
4. Optional, for drawings from CSVs: clone QET_Automation to `%USERPROFILE%\QET_Automation` (needs a separate invite):
   ```powershell
   git clone https://github.com/JoshuaGemanie/QET_Automation.git $env:USERPROFILE\QET_Automation
   ```
5. Restart Claude. Start a chat with: "Read tools\AgentPrompts\README.md from the automation-tools plugin and
   pick the card for <job>."

## Update

```powershell
claude plugin marketplace update automation-tools
```
```powershell
claude plugin update automation-tools@automation-tools
```

## For the owner: publishing changes

`python export.py` copies the tool folders into this repo again (originals are only read; build output, backups,
screenshots and files over 1 MB are left out). Then commit and push.

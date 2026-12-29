# last30days Multi-Topic News - iPad Widget

Auto-refreshing news feeds powered by **`mvanhorn/last30days-skill`** across free sources (`YouTube`, `Digg`, `Techmeme`, `arXiv`, `News RSS`, `Hacker News`, `GitHub`, `Polymarket`, and `Reddit` when unblocked).

## Available Widget Parameters (8 Topics)
Set the **Parameter** field on any Scriptable iPad widget:

| Parameter | Feed | Window | Sort | Focus |
| --- | --- | --- | --- | --- |
| *(blank)* or `ai` | **AI News** | 7d | Fresh | Frontier labs, major AI announcements |
| `models` | **Models News** | 14d | Fresh | New model launches (GPT, Claude, Gemini, Llama, DeepSeek, Qwen) |
| `agents` | **Agents News** | 14d | Fresh | Coding agents, Claude Code, Codex, Cursor, MCP |
| `stocks` | **Stocks News** | 7d | Fresh | S&P 500, Nasdaq, Fed, NVDA/AAPL/MSFT/GOOGL |
| `crypto` | **Crypto News** | 7d | Fresh | Bitcoin, Ethereum, Solana, ETF & market news |
| `tech` | **Tech News** | 7d | Hot | Software engineering, dev tools, startups |
| `indonesia` | **Indonesia News** | 14d | Fresh | National news, politics, economy, IHSG/rupiah |
| `design` | **Design News** | 30d | Hot | UI/UX, Figma, Tailwind CSS, web design |

## Live Feed URLs (raw GitHub - no billing or Pages required)
- `https://raw.githubusercontent.com/juanvalno/last30days-ipad-widget/gh-pages/feeds/<slug>.json`
- Combined feed: `https://raw.githubusercontent.com/juanvalno/last30days-ipad-widget/gh-pages/all-news.json`

## Scriptable Setup on iPad (free)
1. Install **Scriptable** from the App Store (100% free).
2. Copy script from: `https://raw.githubusercontent.com/juanvalno/last30days-ipad-widget/main/ipad/last30days-ai-widget.js`
3. Paste into a new script in Scriptable.
4. Long-press your iPad Home Screen -> **+** -> **Scriptable** -> **Medium** or **Large** -> select the script -> set **Parameter** (blank for `ai`, or any slug above).

## Customize Any Topic
Edit **`topics.json`**:
- `slug`: short Parameter name for Scriptable
- `label`: title displayed on the widget
- `topic`: search topic passed to `last30days`
- `days`: lookback window (e.g. `7` for daily-changing news, `14` or `30` for broader coverage)
- `sort`: `"fresh"` (newest first) or `"hot"` (top engagement first)
- `extra_args`: optional `last30days` CLI flags (e.g. `["--ticker=NVDA:Nvidia"]`)

## Publish Locally (Windows)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\publish_local.ps1
```
*(To refresh only specific topics quickly: `$env:ONLY_SLUGS="models,stocks"; powershell -ExecutionPolicy Bypass -File scripts\publish_local.ps1`)*

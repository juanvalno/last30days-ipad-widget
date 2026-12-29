// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: blue; icon-glyph: newspaper;

// Live raw GitHub URL (works immediately with zero GitHub Pages/Actions needed):
const BASE_URL = "https://raw.githubusercontent.com/juanvalno/last30days-ipad-widget/gh-pages";

// Set widget Parameter on iPad:
// Leave BLANK for "top" (best-scoring mixed hot news across all topics, AI prioritized!)
// Or pick one topic: ai, models, agents, stocks, crypto, tech, indonesia, design
const VALID_SLUGS = ["top", "ai", "models", "agents", "stocks", "crypto", "tech", "indonesia", "design"];
const RAW_PARAM = (args.widgetParameter || "top").trim().toLowerCase() || "top";
const PARAM_SLUG = (RAW_PARAM === "mix" || RAW_PARAM === "all") ? "top" : RAW_PARAM;
const FEED_URL = `${BASE_URL}/feeds/${PARAM_SLUG}.json`;
const WEB_URL = "https://github.com/juanvalno/last30days-ipad-widget";
const CACHE_FILE = `last30days-cache-${PARAM_SLUG}.json`;

async function loadFeed() {
  const fm = FileManager.local();
  const cachePath = fm.joinPath(fm.documentsDirectory(), CACHE_FILE);
  try {
    const req = new Request(FEED_URL);
    req.timeoutInterval = 12;
    const data = await req.loadJSON();
    fm.writeString(cachePath, JSON.stringify(data));
    return { data, offline: false };
  } catch (err) {
    if (fm.fileExists(cachePath)) {
      const cached = JSON.parse(fm.readString(cachePath));
      return { data: cached, offline: true };
    }
    return { data: null, offline: true };
  }
}

function buildWidget(result, family) {
  const w = new ListWidget();
  w.url = WEB_URL;
  w.backgroundColor = Color.dynamic(new Color("#FFFFFF"), new Color("#0F172A"));
  w.setPadding(14, 16, 14, 16);

  const fg = Color.dynamic(new Color("#0F172A"), new Color("#F8FAFC"));
  const muted = Color.dynamic(new Color("#64748B"), new Color("#94A3B8"));
  const accent = Color.dynamic(new Color("#2563EB"), new Color("#60A5FA"));
  const dividerColor = Color.dynamic(new Color("#E2E8F0"), new Color("#1E293B"));

  const topicLabel = (result.data && result.data.label) || PARAM_SLUG.toUpperCase();
  const modeTag = (result.data && result.data.sort === "hot") ? "Hot" : "Fresh";

  // Header
  const header = w.addStack();
  header.layoutHorizontally();
  header.centerAlignContent();

  const title = header.addText(`${topicLabel} News`);
  title.font = Font.boldSystemFont(15);
  title.textColor = fg;

  header.addSpacer();

  const badge = header.addText(
    result.offline ? "Cached" : (PARAM_SLUG === "top" ? "Top Mix" : `${modeTag} · ${result.data.window_days || 30}d`)
  );
  badge.font = Font.semiboldSystemFont(11);
  badge.textColor = accent;

  w.addSpacer(8);

  if (!result.data || !(result.data.stories || []).length) {
    const empty = w.addText(
      `No feed found for "${PARAM_SLUG}".\nValid parameters: ${VALID_SLUGS.join(", ")}`
    );
    empty.font = Font.systemFont(12);
    empty.textColor = muted;
    return w;
  }

  const stories = result.data.stories;
  const maxRows = family === "large" ? 5 : family === "small" ? 2 : 3;
  const visible = stories.slice(0, maxRows);

  visible.forEach((s, i) => {
    const row = w.addStack();
    row.layoutVertically();
    row.url = s.url || WEB_URL;

    const headline = row.addText(s.title);
    headline.font = Font.mediumSystemFont(family === "large" ? 13 : 12);
    headline.textColor = fg;
    headline.lineLimit = 2;

    row.addSpacer(2);

    const metaParts = [];
    if (PARAM_SLUG === "top" && s.topic_label) metaParts.push(s.topic_label);
    if (s.source) metaParts.push(s.source);
    if (s.date) metaParts.push(s.date);
    if (s.meta) metaParts.push(s.meta);
    const meta = row.addText(metaParts.join(" · "));
    meta.font = Font.systemFont(10);
    meta.textColor = muted;
    meta.lineLimit = 1;

    if (i < visible.length - 1) {
      w.addSpacer(6);
      const line = w.addStack();
      line.backgroundColor = dividerColor;
      line.size = new Size(0, 1);
      w.addSpacer(6);
    }
  });

  if (family === "large" && (result.data.markets || []).length) {
    w.addSpacer(8);
    const market = result.data.markets[0];
    const pm = w.addText("Polymarket: " + market.title);
    pm.font = Font.mediumSystemFont(10);
    pm.textColor = accent;
    pm.lineLimit = 1;
    pm.url = market.url || WEB_URL;
  }

  w.addSpacer();

  const dt = result.data.generated_at ? new Date(result.data.generated_at) : null;
  const stamp = dt
    ? "Updated " + dt.toLocaleString("en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })
    : "Daily 06:00 WIB";
  const footer = w.addText(stamp);
  footer.font = Font.systemFont(10);
  footer.textColor = muted;

  w.refreshAfterDate = new Date(Date.now() + 4 * 60 * 60 * 1000);
  return w;
}

const family = config.widgetFamily || "large";
const result = await loadFeed();
const widget = buildWidget(result, family);

if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  await widget.presentLarge();
}
Script.complete();

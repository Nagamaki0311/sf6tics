"use strict";

const $ = id => document.getElementById(id);
const storeKey = "sf6tics-scenes-v1";
const names = { zangief: "ザンギエフ", ryu: "リュウ", akuma: "豪鬼", dhalsim: "ダルシム" };
const translatedMoves = {
  "Double Lariat": "ダブルラリアット", "Cyclone Lariat": "サイクロンラリアット",
  "Screw Piledriver": "スクリューパイルドライバー", "Hadoken": "波動拳",
  "Shoryuken": "昇龍拳", "Gou Hadoken": "豪波動拳",
  "Gou Shoryuken": "豪昇龍拳", "Zanku Hadoken": "斬空波動拳",
};
const categories = {
  normal: "通常技", unique: "特殊技", special: "必殺技", super: "スーパーアーツ",
  throw: "投げ", system: "システム技",
};
const findingNames = {
  ground_move_punished: "地上技の硬直への飛び込み",
  excluded_launch: "相手を浮かせた場面",
  fireball_rush_pressure: "地上弾からのラッシュ",
  air_fireball_followup: "空中弾からの地上攻撃",
  anti_air_stopped_jump: "対空成功",
  anti_air_attempt_failed: "対空を出したが迎撃できなかった",
  guarded_jump: "ジャンプ攻撃をガード",
  no_anti_air_option: "成立する対空なし",
  missed_anti_air: "対空機会を逃した",
  needs_confirmation: "判定保留",
};
let observations = [];
let requestInProgress = false;
let currentFighter = null;

function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok && !response.headers.get("Content-Type")?.includes("application/json")) {
    throw new Error("読み込みに失敗しました。");
  }
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "処理に失敗しました。");
  return result;
}

function showError(id, message = "") {
  $(id).textContent = message;
  $(id).hidden = !message;
}

function clock(seconds) {
  return String(Math.floor(seconds / 60)) + ":" + String(seconds % 60).padStart(2, "0");
}

function button(label, action) {
  const node = element("button", label);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}

function renderAnalysis(result) {
  const root = $("analysis-result");
  root.replaceChildren();
  $("export").disabled = !observations.length;
  if (!result.scenes.length) {
    root.append(element("p", "場面を追加すると、判定と練習案が表示されます。"));
    return;
  }
  const summary = element("p", "確認できた対空機会 " + result.confirmed_anti_air_opportunities +
    "件 ／ 対空ミス " + result.missed_anti_air_opportunities + "件");
  summary.className = "summary";
  root.append(summary);
  for (const record of result.scenes) {
    const scene = record.observation;
    const article = element("article");
    article.className = "finding";
    article.append(
      element("h3", "R" + scene.round + " · " + clock(scene.video_second) + " · " + findingNames[record.finding]),
      element("p", record.evidence),
      element("p", record.practice),
      button("この場面を削除", () => updateScenes(() => observations.filter(item => item.id !== scene.id))),
    );
    root.append(article);
  }
}

async function updateScenes(next, onSuccess) {
  if (requestInProgress) return;
  requestInProgress = true;
  showError("analysis-error");
  try {
    const proposed = await next();
    const result = await request("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(proposed),
    });
    observations = proposed;
    renderAnalysis(result);
    try {
      localStorage.setItem(storeKey, JSON.stringify(observations));
    } catch {
      showError("analysis-error", "ブラウザに保存できませんでした。JSONを保存してください。");
    }
    if (onSuccess) onSuccess();
  } catch (error) {
    showError("analysis-error", error.message);
  } finally {
    requestInProgress = false;
  }
}

const form = $("scene-form");
form.elements.sequence.addEventListener("change", () => {
  $("jump-fields").hidden = form.elements.sequence.value !== "jump_in";
});
form.addEventListener("submit", event => {
  event.preventDefault();
  const values = new FormData(form);
  const scene = {
    id: crypto.randomUUID(),
    round: Number(values.get("round")),
    video_second: Number(values.get("video_second")),
    sequence: values.get("sequence"),
    outcome: values.get("outcome"),
  };
  if (scene.sequence === "jump_in") {
    scene.prior_ground_attack = values.get("prior_ground_attack") === "on";
    const available = values.get("anti_air_available");
    scene.anti_air_available = available ? available === "true" : null;
    scene.anti_air_result = values.get("anti_air_result");
  }
  updateScenes(() => [...observations, scene], () => {
    form.elements.video_second.value = "";
    form.elements.video_second.focus();
  });
});

function appendImported(items) {
  if (!Array.isArray(items) || items.some(item => !item || typeof item !== "object" || Array.isArray(item))) {
    throw new Error("場面を含むJSON配列を指定してください。");
  }
  return [...observations, ...items.map(item => ({ ...item, id: crypto.randomUUID() }))];
}

$("sample").addEventListener("click", () =>
  updateScenes(async () => appendImported(await request("/examples/scenes.json"))),
);
$("scene-file").addEventListener("change", event => {
  const file = event.currentTarget.files[0];
  event.currentTarget.value = "";
  if (!file) return;
  updateScenes(async () => {
    if (file.size > 256 * 1024) throw new Error("256 KB以下のJSONを指定してください。");
    return appendImported(JSON.parse(await file.text()));
  });
});
$("export").addEventListener("click", () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(observations, null, 2)], { type: "application/json" }));
  const link = element("a");
  link.href = url;
  link.download = "sf6tics-scenes.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

function display(value) {
  return value === null || value === undefined || value === "" ? "—" : value;
}

function fighterName(item) {
  return names[item.id] || item.name.ja || item.name.en;
}

function moveName(move) {
  return move.name.ja || translatedMoves[move.name.en] || move.name.en;
}

function showMove(move) {
  const detail = $("move-detail");
  const source = move.source;
  const details = [
    ["ダメージ", move.damageText || move.damage],
    ["全体", move.totalFrames],
    ["無敵", move.invuln],
    ["アーマー", move.armor],
    ["資料上の攻撃距離", move.attackRange],
    ["キャンセル", move.cancel?.join(" / ")],
    ["属性", move.properties?.join(" / ")],
    ["ドライブ増加", move.driveGauge?.gain],
    ["ガード時のドライブ変動", move.driveGauge?.dealtOnBlock],
    ["ヒット時のドライブ変動", move.driveGauge?.dealtOnHit],
    ["資料の取得日", source?.fetchedAt?.slice(0, 10)],
  ];
  detail.replaceChildren(element("h3", moveName(move)));
  for (const [label, value] of details) {
    if (display(value) !== "—") detail.append(element("p", label + " " + value));
  }
  if (source?.url?.startsWith("https://wiki.supercombo.gg/")) {
    const link = element("a", "技の出典");
    link.href = source.url;
    detail.append(link);
  }
  if (Number.isInteger(move.onBlock) && move.onBlock < 0) {
    const limit = -move.onBlock;
    detail.append(
      element("p", "ガード後に確認する発生の目安 " + limit + "F以下。距離・キャンセル・入力方式は別途確認。"),
      button("ザンギエフを " + limit + "F以下で検索", async () => {
        $("fighter").value = "zangief";
        $("search").value = "";
        $("startup").value = limit;
        await loadFighter();
        $("move-count").scrollIntoView({ block: "nearest" });
      }),
    );
  }
  detail.hidden = false;
  detail.scrollIntoView({ block: "nearest" });
}

function renderMoves() {
  if (!currentFighter) return;
  const search = $("search").value.normalize("NFKC").trim().toLowerCase();
  const category = $("category").value;
  const startup = Number($("startup").value);
  const filtered = currentFighter.moves.filter(move => {
    const searchable = [moveName(move), move.name.en, move.input.numpad, ...move.aliases]
      .join(" ").normalize("NFKC").toLowerCase();
    return (!category || move.category === category) && searchable.includes(search) &&
      (!startup || (Number.isInteger(move.startup) && move.startup <= startup));
  });
  const rows = filtered.map(move => {
    const row = element("tr");
    const name = element("th");
    name.scope = "row";
    const choice = button(moveName(move), () => showMove(move));
    choice.className = "move";
    name.append(choice);
    row.append(name);
    for (const value of [move.input.numpad, move.startup, move.active, move.recovery, move.onHit, move.onBlock]) {
      row.append(element("td", display(value)));
    }
    return row;
  });
  $("moves").replaceChildren(...rows);
  $("move-count").textContent = filtered.length ? filtered.length + "件" : "条件に合う技がありません";
  $("move-detail").hidden = true;
}

async function loadFighter() {
  const id = $("fighter").value;
  if (!id) return;
  showError("data-error");
  try {
    const fighter = await request("/api/characters/" + encodeURIComponent(id));
    if ($("fighter").value !== id) return;
    currentFighter = fighter;
    $("category").replaceChildren(new Option("すべて", ""));
    const unique = [...new Set(fighter.moves.map(move => move.category))].sort();
    for (const key of unique) $("category").add(new Option(categories[key] || key, key));
    renderMoves();
  } catch (error) {
    if ($("fighter").value === id) showError("data-error", error.message);
  }
}

async function loadCatalog() {
  try {
    const catalog = await request("/api/catalog");
    const count = catalog.characters.reduce((total, item) => total + item.moveCount, 0);
    $("snapshot").textContent = catalog.characters.length + "キャラ · " + count +
      "技 · データ生成 " + catalog.source.generatedAt.slice(0, 10) +
      " · 出典版 " + catalog.source.revision.slice(0, 7);
    for (const item of catalog.characters) $("fighter").add(new Option(fighterName(item), item.id));
    $("fighter").value = "zangief";
    await loadFighter();
  } catch (error) {
    $("snapshot").textContent = "技データを読み込めませんでした";
    showError("data-error", error.message);
  }
}

$("fighter").addEventListener("change", loadFighter);
for (const id of ["search", "category", "startup"]) $(id).addEventListener("input", renderMoves);
renderAnalysis({ scenes: [] });
updateScenes(() => JSON.parse(localStorage.getItem(storeKey) || "[]"));
loadCatalog();

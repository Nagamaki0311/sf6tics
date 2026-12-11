"use strict";

const $ = id => document.getElementById(id);
const storeKey = "sf6tics-scenes-v1";
const names = { zangief: "ザンギエフ", ryu: "リュウ", akuma: "豪鬼", dhalsim: "ダルシム", dee_jay: "ディージェイ" };
const translatedMoves = {
  "Double Lariat": "ダブルラリアット", "Cyclone Lariat": "サイクロンラリアット",
  "Screw Piledriver": "スクリューパイルドライバー", "Hadoken": "波動拳",
  "Shoryuken": "昇龍拳", "Gou Hadoken": "豪波動拳",
  "Yoga Uppercut": "ヨガアッパーカット", "Jackknife Maximum": "ジャックナイフマキシマム",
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
  needs_confirmation: "対空条件を確認",
  punish_confirmed: "ガード後に反撃が成立", punish_timing: "ガード後の入力が遅れた",
  punish_range: "反撃が届かなかった", punish_review: "ガード後の反撃を確認",
  wakeup_hit: "起き上がりの攻防で被弾", wakeup_review: "起き上がりの対応を確認",
  conversion_dropped: "ヒット後の追撃が途切れた", conversion_completed: "ヒット後の対応を確認",
  conversion_review: "ヒット確認と追撃を確認",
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
  if (document.documentElement.dataset.hosting === "static") {
    if (url === "/api/analyze") return staticAnalysis(JSON.parse(options.body));
    if (url === "/api/catalog") url = "/data/catalog.json";
    else if (url.startsWith("/api/characters/")) url = url.replace("/api/", "/data/") + ".json";
  }
  const response = await fetch(new URL(url.slice(1), document.baseURI), options);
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

const form = $("scene-form");
const responses = {
  blocked_move: ["反撃の結果", [
    ["unknown", "不明"], ["confirmed", "成立を確認"], ["late", "入力が遅れたと確認"],
    ["out_of_range", "技が届かなかった"], ["not_attempted", "反撃を出さなかった"],
  ]],
  wakeup_pressure: ["起き上がりに選んだ行動", [
    ["unknown", "不明"], ["guard", "ガード"], ["attack", "打撃"], ["throw_tech", "投げ抜け"],
    ["jump", "ジャンプ"], ["reversal", "無敵技などのリバーサル"],
  ]],
  hit_conversion: ["追撃の結果", [
    ["unknown", "不明"], ["converted", "予定のルートを完走"], ["dropped", "予定の追撃が途切れた"],
    ["intentional_stop", "意図して止めた"],
  ]],
};
const controlNames = { modern: "モダン", classic: "クラシック", unknown: "操作タイプ不明" };
let activeResult = { scenes: [], priorities: {} };
let selectedId = null;
let editingId = null;
let roster = [];
const fighters = new Map();

function playerName(id) {
  const fighter = roster.find(item => item.id === id);
  return fighter ? fighterName(fighter) : names[id] || id;
}

function showView() {
  const frames = location.hash === "#frames";
  for (const id of ["analysis", "frames"]) {
    const current = (id === "frames") === frames;
    $(id).hidden = !current;
    if (current) $(id + "-link").setAttribute("aria-current", "page");
    else $(id + "-link").removeAttribute("aria-current");
  }
}

function route(view) {
  if (location.hash !== "#" + view) location.hash = view;
  showView();
}

function findingName(record) {
  return findingNames[record.finding] || record.finding;
}

function selectScene(id, scroll = false) {
  selectedId = id;
  renderAnalysis(activeResult);
  if (scroll) {
    $("detail-title").tabIndex = -1;
    $("detail-title").focus();
  }
}

function renderPriorities(result, visible, filter) {
  const root = $("focus-content");
  root.replaceChildren();
  if (!visible.length) {
    root.append(element("p", "場面を記録すると、確認した課題と練習の候補が表示されます。"));
    return;
  }
  const counts = element("p", "対空機会 " + visible.filter(row => row.confirmed_anti_air_opportunity).length +
    "件 ／ 対空ミス " + visible.filter(row => row.finding === "missed_anti_air").length + "件");
  counts.className = "mono small muted";
  root.append(counts);
  const priorities = Object.entries(result.priorities)
    .filter(([character]) => !filter || character === filter)
    .flatMap(([character, entries]) => entries.map(entry => ({ character, ...entry })))
    .sort((a, b) => b.observations - a.observations || b.matches - a.matches);
  if (!priorities.length) {
    root.append(element("p", "優先課題として集計できる場面はまだありません。場面の詳細から成立条件を確かめられます。"));
    return;
  }
  const selectedCharacter = visible.find(row => row.observation.id === selectedId)?.player_character;
  const currentIndex = filter ? 0 : priorities.findIndex(entry => entry.character === selectedCharacter);
  const [first] = priorities.splice(Math.max(0, currentIndex), 1);
  const others = priorities;
  const title = element("h3", first.drill.title);
  title.className = "priority-title";
  const stats = element("p", playerName(first.character) + " · " + first.observations + "場面" +
    (first.matches ? " / 試合IDあり " + first.matches + "試合" : ""));
  stats.className = "small muted";
  root.append(title, stats, element("p", first.drill.focus),
    button("この場面を見る", () => {
      $("scene-fighter").value = first.character;
      selectScene(first.scene_ids[0], true);
    }));
  if (others.length) {
    const list = element("ul");
    list.className = "other-priorities";
    for (const entry of others) {
      const item = element("li");
      item.append(button(playerName(entry.character) + " · " + findingName(entry) + " " + entry.observations + "件", () => {
        $("scene-fighter").value = entry.character;
        selectScene(entry.scene_ids[0], true);
      }));
      list.append(item);
    }
    const rest = element("details");
    rest.append(element("summary", "ほかの確認項目"), list);
    root.append(rest);
  }
}

function appendDetail(root, label, value) {
  const part = element("div");
  part.className = "detail-group";
  part.append(element("h3", label), element("p", value));
  root.append(part);
}

function renderSceneDetail(record) {
  const root = $("analysis-result");
  root.replaceChildren();
  if (!record) {
    root.append(element("p", "一覧で選んだ場面の根拠と練習手順を表示します。"));
    return;
  }
  const scene = record.observation;
  const meta = element("p", playerName(record.player_character) + " · " + controlNames[record.controls] +
    " · R" + scene.round + " / " + clock(scene.video_second) +
    (scene.opponent_character ? " · 対 " + playerName(scene.opponent_character) : "") +
    (scene.match_id ? " · " + scene.match_id : ""));
  meta.className = "small muted";
  const heading = element("p", findingName(record));
  heading.className = "scene-heading";
  root.append(meta, heading);
  appendDetail(root, "判断の根拠", record.evidence);
  if (record.frame_context) {
    const frames = record.frame_context;
    const name = frames.name.ja || translatedMoves[frames.name.en] || frames.name.en;
    const number = Number.isInteger(frames.on_block) ? frames.on_block + "F" : "未収録";
    appendDetail(root, "資料上のガード差", name + " " + number);
    if (frames.startup_ceiling) {
      root.append(button("発生 " + frames.startup_ceiling + "F以下を表示", () =>
        openFrames(record.player_character, { startup: frames.startup_ceiling })));
    }
  }
  const drill = record.drill;
  if (drill) {
    appendDetail(root, "意識する点", drill.focus);
    const steps = element("ol");
    steps.className = "drill-steps";
    for (const step of drill.steps) steps.append(element("li", step));
    root.append(element("h3", "トレモで試す"), steps);
    appendDetail(root, "達成の目安", drill.goal);
    if (drill.reference) {
      root.append(button("参考技のデータを見る", () =>
        openFrames(record.player_character, { move: drill.reference })));
    }
  } else {
    appendDetail(root, "集計上の扱い", record.practice);
  }
  const actions = element("div");
  actions.className = "detail-actions";
  actions.append(
    button("この場面を編集", () => editScene(record)),
    button("この場面を削除", () => updateScenes(() => observations.filter(item => item.id !== scene.id), () => {
      if (editingId === scene.id) cancelEdit();
    })),
  );
  root.append(actions);
}

function renderAnalysis(result) {
  activeResult = result;
  const filter = $("scene-fighter").value;
  const visible = result.scenes.filter(record => !filter || record.player_character === filter);
  const selected = visible.find(record => record.observation.id === selectedId) || visible.at(-1);
  selectedId = selected?.observation.id ?? null;
  $("export").disabled = !observations.length;
  $("scene-count").textContent = visible.length + "件";
  $("scene-empty").hidden = Boolean(visible.length);
  const root = $("scene-list");
  root.replaceChildren();
  for (const record of visible.slice().reverse()) {
    const scene = record.observation;
    const item = element("li");
    const choice = button("", () => selectScene(scene.id, matchMedia("(max-width: 760px)").matches));
    choice.className = "scene-link";
    choice.setAttribute("aria-pressed", String(scene.id === selectedId));
    choice.append(element("span", findingName(record)),
      element("small", playerName(record.player_character) + " · R" + scene.round + " / " + clock(scene.video_second)));
    item.append(choice);
    root.append(item);
  }
  renderPriorities(result, visible, filter);
  renderSceneDetail(selected);
}

async function updateScenes(next, onSuccess) {
  if (requestInProgress) return;
  requestInProgress = true;
  $("save-scene").disabled = true;
  showError("analysis-error");
  try {
    const proposed = await next();
    const result = Array.isArray(proposed) && proposed.length === 0 ? { scenes: [], priorities: {} } : await request("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(proposed),
    });
    observations = proposed;
    if (onSuccess) onSuccess();
    renderAnalysis(result);
    try {
      localStorage.setItem(storeKey, JSON.stringify(observations));
    } catch {
      showError("analysis-error", "ブラウザに保存できませんでした。JSONを保存してください。");
    }
  } catch (error) {
    showError("analysis-error", error.message);
  } finally {
    $("save-scene").disabled = false;
    requestInProgress = false;
  }
}

function profileNote() {
  const fighter = roster.find(item => item.id === form.elements.player_character.value);
  $("profile-note").textContent = fighter?.coached ? "キャラ別の対空練習に対応" : "共通の場面分析に対応";
}

function updateForm() {
  const sequence = form.elements.sequence.value;
  const response = responses[sequence];
  $("jump-fields").hidden = sequence !== "jump_in";
  $("outcome-field").hidden = sequence === "blocked_move" || sequence === "launch";
  $("response-field").hidden = !response;
  $("opponent-field").hidden = sequence !== "blocked_move";
  $("opponent-move-field").hidden = sequence !== "blocked_move";
  if (response) {
    $("response-title").textContent = response[0];
    form.elements.response.replaceChildren(...response[1].map(([value, label]) => new Option(label, value)));
  }
}

async function getFighter(id) {
  if (!fighters.has(id)) {
    fighters.set(id, await request("/api/characters/" + encodeURIComponent(id)));
  }
  return fighters.get(id);
}

async function setOpponentMoves(selected = "") {
  const id = form.elements.opponent_character.value;
  const select = form.elements.opponent_move;
  select.replaceChildren(new Option("未選択", ""));
  if (!id) return;
  try {
    const fighter = await getFighter(id);
    if (id !== form.elements.opponent_character.value) return;
    select.replaceChildren(new Option("未選択", ""), ...fighter.moves.map(move =>
      new Option(moveName(move) + " · " + display(move.input.numpad) + " · " + display(move.onBlock), move.id)));
    select.value = selected;
    if (!select.value) select.value = "";
  } catch (error) {
    showError("analysis-error", error.message);
  }
}

function cancelEdit() {
  editingId = null;
  form.elements.video_second.value = "";
  $("save-scene").textContent = "追加して分析";
  $("cancel-edit").hidden = true;
}

function editScene(record) {
  const scene = record.observation;
  editingId = scene.id;
  form.elements.player_character.value = record.player_character;
  form.elements.controls.value = record.controls;
  form.elements.sequence.value = scene.sequence;
  updateForm();
  for (const name of ["round", "video_second", "outcome", "match_id", "spacing", "position", "response", "opponent_character", "anti_air_result"]) {
    form.elements[name].value = scene[name] ?? (["match_id", "opponent_character"].includes(name) ? "" : "unknown");
  }
  form.elements.prior_ground_attack.checked = scene.prior_ground_attack === true;
  form.elements.anti_air_available.value = scene.anti_air_available == null ? "" : String(scene.anti_air_available);
  setOpponentMoves(scene.opponent_move);
  profileNote();
  $("save-scene").textContent = "変更を保存";
  $("cancel-edit").hidden = false;
  form.elements.video_second.focus();
}

form.elements.sequence.addEventListener("change", updateForm);
form.elements.player_character.addEventListener("change", profileNote);
form.elements.opponent_character.addEventListener("change", () => setOpponentMoves());
$("cancel-edit").addEventListener("click", cancelEdit);
$("scene-fighter").addEventListener("change", () => renderAnalysis(activeResult));
form.addEventListener("submit", event => {
  event.preventDefault();
  const values = new FormData(form);
  const sequence = values.get("sequence");
  const scene = {
    id: editingId || crypto.randomUUID(),
    round: Number(values.get("round")),
    video_second: Number(values.get("video_second")),
    player_character: values.get("player_character"),
    controls: values.get("controls"),
    sequence,
    outcome: sequence === "blocked_move" ? "blocked" : sequence === "launch" ? "unknown" : values.get("outcome"),
    position: values.get("position"),
    spacing: values.get("spacing"),
  };
  const matchId = values.get("match_id").trim();
  if (matchId) scene.match_id = matchId;
  if (responses[sequence]) scene.response = values.get("response");
  if (sequence === "blocked_move" && values.get("opponent_character")) {
    scene.opponent_character = values.get("opponent_character");
    if (values.get("opponent_move")) scene.opponent_move = values.get("opponent_move");
  } else if (sequence === "jump_in") {
    scene.prior_ground_attack = values.get("prior_ground_attack") === "on";
    const available = values.get("anti_air_available");
    scene.anti_air_available = available ? available === "true" : null;
    scene.anti_air_result = values.get("anti_air_result");
  }
  updateScenes(
    () => editingId ? observations.map(item => item.id === editingId ? scene : item) : [...observations, scene],
    () => {
      selectedId = scene.id;
      const filter = $("scene-fighter");
      if (filter.value && filter.value !== scene.player_character) filter.value = scene.player_character;
      cancelEdit();
      if (matchMedia("(max-width: 760px)").matches) {
        const heading = $("detail-title");
        heading.tabIndex = -1;
        heading.focus();
      } else {
        form.elements.video_second.focus();
      }
    },
  );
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
  detail.replaceChildren(element("h2", moveName(move)), element("p", "発生 " + display(move.startup) + "F · 入力 " + display(move.input.numpad)));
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
      button("使用キャラを " + limit + "F以下で検索", () =>
        openFrames(form.elements.player_character.value, { startup: limit })),
    );
  }
  if (matchMedia("(max-width: 760px)").matches) detail.scrollIntoView({ block: "nearest" });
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
  $("move-detail").replaceChildren(element("h2", "技の詳細"), element("p", "技名を選ぶと詳細を確認できます。"));
}

async function loadFighter() {
  const id = $("fighter").value;
  if (!id) return;
  showError("data-error");
  try {
    const fighter = await getFighter(id);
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

async function openFrames(character, options) {
  route("frames");
  $("fighter").value = character;
  $("search").value = "";
  $("startup").value = options.startup ?? "";
  await loadFighter();
  if (options.move && currentFighter?.id === character) {
    const move = currentFighter.moves.find(item => item.id === options.move);
    if (move) {
      $("search").value = moveName(move);
      renderMoves();
      showMove(move);
      return;
    }
  }
  $("startup").focus();
}

async function loadCatalog() {
  try {
    const catalog = await request("/api/catalog");
    const count = catalog.characters.reduce((total, item) => total + item.moveCount, 0);
    $("snapshot").textContent = catalog.characters.length + "キャラ · " + count +
      "技 · データ生成 " + catalog.source.generatedAt.slice(0, 10) +
      " · 出典版 " + catalog.source.revision.slice(0, 7);
    roster = catalog.characters;
    form.elements.opponent_character.add(new Option("未選択", ""));
    for (const item of roster) {
      for (const select of [$("fighter"), $("scene-fighter"), form.elements.player_character, form.elements.opponent_character]) {
        select.add(new Option(fighterName(item), item.id));
      }
    }
    form.elements.player_character.value = "zangief";
    $("fighter").value = "zangief";
    profileNote();
    renderAnalysis(activeResult);
    await loadFighter();
  } catch (error) {
    $("snapshot").textContent = "技データを読み込めませんでした";
    showError("data-error", error.message);
  }
}

$("fighter").addEventListener("change", loadFighter);
for (const id of ["search", "category", "startup"]) $(id).addEventListener("input", renderMoves);
window.addEventListener("hashchange", showView);
updateForm();
showView();
renderAnalysis(activeResult);
updateScenes(() => JSON.parse(localStorage.getItem(storeKey) || "[]"));
loadCatalog();

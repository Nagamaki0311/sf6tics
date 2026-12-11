"use strict";

let runtime;

async function init() {
  importScripts("./runtime/pyodide.js");
  const python = await loadPyodide({ indexURL: new URL("runtime/", self.location.href).href });
  const archive = await fetch("./analysis-engine.zip");
  if (!archive.ok) throw new Error("分析ルールを読み込めませんでした。");
  python.unpackArchive(await archive.arrayBuffer(), "zip", { extractDir: "/sf6tics" });
  python.runPython("import sys, json\nsys.path.insert(0, '/sf6tics')\nfrom sf6tics import analyze_scenes");
  return python;
}

self.onmessage = async ({ data }) => {
  try {
    runtime ||= init().catch(error => {
      runtime = undefined;
      throw error;
    });
    const python = await runtime;
    python.globals.set("scene_json", JSON.stringify(data.scenes));
    try {
      const payload = python.runPython(
        "try:\n    result_json = json.dumps({'result': analyze_scenes(json.loads(scene_json))})\n" +
        "except ValueError as error:\n    result_json = json.dumps({'error': str(error)})\nresult_json"
      );
      self.postMessage({ task: data.task, ...JSON.parse(payload) });
    } finally {
      python.globals.delete("scene_json");
      python.globals.delete("result_json");
    }
  } catch {
    self.postMessage({ task: data.task, error: "分析機能の初期化に失敗しました。ページを再読み込みしてください。" });
  }
};

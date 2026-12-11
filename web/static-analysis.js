"use strict";

// The worker receives scene records through postMessage. Only static assets are fetched.
const staticAnalysis = (() => {
  let worker;
  let rejectTask;
  let currentTask = 0;

  return scenes => new Promise((resolve, reject) => {
    if (rejectTask) {
      reject(new Error("分析処理が実行中です。"));
      return;
    }
    const task = ++currentTask;
    let timeout;
    function stop(error) {
      clearTimeout(timeout);
      rejectTask = undefined;
      worker?.terminate();
      worker = undefined;
      reject(error);
    }
    rejectTask = stop;
    try {
      worker ||= new Worker(new URL("analysis-worker.js", document.baseURI));
      worker.onerror = () => stop(new Error("分析機能を読み込めませんでした。ページを再読み込みしてください。"));
      worker.onmessage = ({ data }) => {
        if (data.task !== task) return;
        clearTimeout(timeout);
        rejectTask = undefined;
        if (data.error) reject(new Error(data.error));
        else resolve(data.result);
      };
      timeout = setTimeout(() => stop(new Error("分析機能の読み込みがタイムアウトしました。もう一度実行してください。")), 45000);
      worker.postMessage({ task, scenes });
    } catch (error) {
      stop(error);
    }
  });
})();

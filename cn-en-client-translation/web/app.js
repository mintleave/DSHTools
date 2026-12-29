(() => {
  "use strict";

  const STORAGE_KEY = "cn-en-client-translation.settings.v1";
  const EXAMPLES = {
    "zh-en": [
      "您好，感谢您的询价。关于您提到的价格，500 件的报价为每件 12.5 美元，FOB 上海，有效期至 2027 年 1 月 15 日。如果订单增加到 2,000 件，我们可以再向工厂申请更好的价格。交期为收到定金后 25 天。附件是我们最新的报价单，请查收。期待您的回复。",
    ].join("\n"),
    "en-zh": [
      "Dear Mr. Miller,",
      "",
      "Thank you for your email. We are reviewing the revised quotation and may be able to confirm the order by 9 January 2027, subject to approval of the final sample. Please note that the delivery date of 20 February 2027 is an estimate, not a guaranteed date.",
      "",
      "Best regards,",
      "Anna",
    ].join("\n"),
  };

  const els = {
    directionInputs: Array.from(document.querySelectorAll('input[name="direction"]')),
    scenario: document.getElementById("scenario"),
    tone: document.getElementById("tone"),
    provider: document.getElementById("provider"),
    configNotice: document.getElementById("configNotice"),
    configNoticeText: document.getElementById("configNoticeText"),
    inputText: document.getElementById("inputText"),
    extraText: document.getElementById("extraText"),
    charCount: document.getElementById("charCount"),
    translateBtn: document.getElementById("translateBtn"),
    translateLabel: document.getElementById("translateLabel"),
    stopBtn: document.getElementById("stopBtn"),
    exampleBtn: document.getElementById("exampleBtn"),
    clearBtn: document.getElementById("clearBtn"),
    copyBtn: document.getElementById("copyBtn"),
    outputText: document.getElementById("outputText"),
    status: document.getElementById("status"),
    errorBox: document.getElementById("errorBox"),
    versionLabel: document.getElementById("versionLabel"),
  };

  const state = {
    config: null,
    hasProvider: false,
    loading: false,
    controller: null,
    maxInput: 12000,
    maxExtra: 600,
    copyResetTimer: null,
  };

  function getDirection() {
    const selected = els.directionInputs.find((input) => input.checked) || els.directionInputs[0];
    return selected ? selected.value : "zh-en";
  }

  function loadStoredSettings() {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (_) {
      return {};
    }
  }

  function persistSettings() {
    try {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          direction: getDirection(),
          scenario: els.scenario.value,
          tone: els.tone.value,
          provider: els.provider.value,
        }),
      );
    } catch (_) {
      // Settings persistence is optional; the page still works without localStorage.
    }
  }

  function restoreSettings() {
    const saved = loadStoredSettings();
    if (saved.direction === "zh-en" || saved.direction === "en-zh") {
      els.directionInputs.forEach((input) => {
        input.checked = input.value === saved.direction;
      });
    }
    if (typeof saved.scenario === "string" && Array.from(els.scenario.options).some((option) => option.value === saved.scenario)) {
      els.scenario.value = saved.scenario;
    }
    if (typeof saved.tone === "string" && Array.from(els.tone.options).some((option) => option.value === saved.tone)) {
      els.tone.value = saved.tone;
    }
  }

  function setStatus(kind, text) {
    els.status.dataset.state = kind;
    els.status.textContent = text;
  }

  function showError(message) {
    els.errorBox.textContent = message;
    els.errorBox.hidden = false;
  }

  function clearError() {
    els.errorBox.textContent = "";
    els.errorBox.hidden = true;
  }

  function updateCharCount() {
    const count = els.inputText.value.length;
    els.charCount.textContent = `${count.toLocaleString("en-US")} / ${state.maxInput.toLocaleString("en-US")}`;
  }

  function setControlsEnabled() {
    const busy = state.loading;
    const ready = Boolean(state.config) && state.hasProvider;

    els.provider.disabled = busy || !ready;
    els.scenario.disabled = busy || !ready;
    els.tone.disabled = busy || !ready;
    els.directionInputs.forEach((input) => {
      input.disabled = busy || !ready;
    });
    els.translateBtn.disabled = busy || !ready;
    els.translateLabel.textContent = busy ? "翻译中…" : "翻译";
    els.stopBtn.hidden = !busy;
    els.inputText.readOnly = busy;
    els.extraText.readOnly = busy;
    els.exampleBtn.disabled = busy;
    els.clearBtn.disabled = busy;
    els.copyBtn.disabled = busy || !els.outputText.value.trim();
  }

  function renderProviders(config) {
    const saved = loadStoredSettings();
    const providers = Array.isArray(config.providers) ? config.providers : [];
    const available = providers.filter((provider) => provider.configured).map((provider) => provider.id);

    els.provider.innerHTML = "";
    providers.forEach((provider) => {
      const option = document.createElement("option");
      option.value = provider.id;
      option.disabled = !provider.configured;
      option.title = provider.configured ? "" : (provider.reason || "尚未配置");
      const model = provider.model && provider.model !== "未指定" ? ` · ${provider.model}` : "";
      option.textContent = `${provider.label}${model}${provider.configured ? "" : "（未配置）"}`;
      els.provider.appendChild(option);
    });

    state.hasProvider = available.length > 0;

    if (!state.hasProvider) {
      if (els.provider.options.length > 0) els.provider.selectedIndex = 0;
      els.configNotice.hidden = false;
      const reasons = providers
        .filter((provider) => !provider.configured)
        .map((provider) => `${provider.label}：${provider.reason || "尚未配置"}`)
        .join("；");
      els.configNoticeText.textContent = reasons
        ? `请先在启动服务的终端完成配置并重启：${reasons}`
        : "请按下方说明配置翻译模型后重启服务。";
      setControlsEnabled();
      return;
    }

    let chosen = saved.provider || config.default_provider;
    if (!available.includes(chosen)) {
      chosen = available.includes(config.default_provider) ? config.default_provider : available[0];
    }
    els.provider.value = chosen;
    els.configNotice.hidden = true;
    setControlsEnabled();
  }

  async function loadConfig() {
    setStatus("idle", "正在读取配置…");
    try {
      const response = await fetch("/api/config", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`配置接口返回 HTTP ${response.status}`);
      }
      const config = await response.json();
      state.config = config;
      state.maxInput = Number(config.limits && config.limits.max_input_chars) || 12000;
      state.maxExtra = Number(config.limits && config.limits.max_extra_chars) || 600;
      els.inputText.maxLength = state.maxInput;
      els.extraText.maxLength = state.maxExtra;
      if (config.version) els.versionLabel.textContent = `v${config.version}`;
      renderProviders(config);
      updateCharCount();
      setStatus("idle", state.hasProvider ? "等待输入" : "需要配置模型");
    } catch (error) {
      state.config = null;
      state.hasProvider = false;
      els.provider.innerHTML = "";
      const option = document.createElement("option");
      option.value = "";
      option.textContent = "配置读取失败";
      els.provider.appendChild(option);
      els.configNotice.hidden = false;
      els.configNoticeText.textContent = "无法读取页面配置，请确认本地服务正在运行后刷新页面。";
      setControlsEnabled();
      setStatus("error", "配置读取失败");
      showError(error instanceof Error ? error.message : "无法读取配置");
    }
  }

  function loadExample() {
    if (state.loading) return;
    if (els.inputText.value.trim() && !window.confirm("载入示例会替换当前输入，继续吗？")) return;
    els.inputText.value = EXAMPLES[getDirection()] || EXAMPLES["zh-en"];
    els.outputText.value = "";
    els.copyBtn.disabled = true;
    clearError();
    updateCharCount();
    setStatus("idle", state.hasProvider ? "示例已载入，可点击翻译" : "示例已载入，请先配置模型");
    els.inputText.focus();
  }

  function clearAll() {
    if (state.loading) return;
    els.inputText.value = "";
    els.extraText.value = "";
    els.outputText.value = "";
    els.copyBtn.disabled = true;
    clearError();
    updateCharCount();
    setStatus("idle", state.hasProvider ? "等待输入" : "需要配置模型");
    els.inputText.focus();
  }

  function stopTranslation() {
    if (state.controller) state.controller.abort();
  }

  function processSseBlock(rawBlock, handlers) {
    for (const rawLine of rawBlock.split("\n")) {
      const line = rawLine.trim();
      if (!line.startsWith("data:")) continue;
      const data = line.slice(5).trim();
      if (!data) continue;
      let event;
      try {
        event = JSON.parse(data);
      } catch (_) {
        continue;
      }
      if (event.type === "delta" && typeof event.text === "string") {
        handlers.onDelta(event.text);
      } else if (event.type === "done") {
        handlers.onDone(event);
      } else if (event.type === "error") {
        handlers.onError(event.message || "翻译失败");
      }
    }
  }

  async function translate() {
    if (state.loading) return;
    clearError();

    if (!els.inputText.value.trim()) {
      setStatus("error", "请先输入原文");
      showError("请先输入要翻译的内容。");
      els.inputText.focus();
      return;
    }
    if (!state.hasProvider || !els.provider.value) {
      setStatus("error", "未配置模型");
      showError("还没有可用的翻译模型，请先按页面提示配置后重启服务。");
      return;
    }

    const payload = {
      text: els.inputText.value,
      extra: els.extraText.value,
      direction: getDirection(),
      scenario: els.scenario.value,
      tone: els.tone.value,
      provider: els.provider.value,
    };

    const controller = new AbortController();
    state.controller = controller;
    state.loading = true;
    els.outputText.value = "";
    setStatus("busy", "正在翻译…");
    setControlsEnabled();

    let output = "";
    let finishReason = null;
    let streamError = null;

    try {
      const response = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
        body: JSON.stringify(payload),
        signal: controller.signal,
        cache: "no-store",
      });

      if (!response.ok) {
        let message = `请求失败（HTTP ${response.status}）`;
        try {
          const data = await response.json();
          if (data && typeof data.error === "string") message = data.error;
        } catch (_) {
          // Keep the HTTP status fallback message.
        }
        throw new Error(message);
      }
      if (!response.body) {
        throw new Error("浏览器不支持流式读取，请换用新版 Chrome、Edge 或 Firefox。");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let separator;
        while ((separator = buffer.indexOf("\n\n")) !== -1) {
          const rawBlock = buffer.slice(0, separator);
          buffer = buffer.slice(separator + 2);
          processSseBlock(rawBlock, {
            onDelta(text) {
              output += text;
              els.outputText.value = output;
              els.outputText.scrollTop = els.outputText.scrollHeight;
            },
            onDone(event) {
              finishReason = event.finish_reason || null;
            },
            onError(message) {
              streamError = message;
            },
          });
        }
      }
      buffer += decoder.decode();
      if (buffer.trim()) {
        processSseBlock(buffer, {
          onDelta(text) {
            output += text;
            els.outputText.value = output;
          },
          onDone(event) {
            finishReason = event.finish_reason || null;
          },
          onError(message) {
            streamError = message;
          },
        });
      }

      if (streamError) throw new Error(streamError);
      if (!output.trim()) {
        throw new Error("模型没有返回译文内容，请检查模型配置或稍后重试。");
      }
      if (finishReason === "length") {
        setStatus("warn", "完成 · 可能被截断");
        showError("模型达到了输出长度上限，译文可能不完整。建议分段翻译。");
      } else {
        setStatus("ok", "已完成");
      }
    } catch (error) {
      if (error && error.name === "AbortError") {
        setStatus("stopped", "已停止");
      } else {
        setStatus("error", "翻译失败");
        showError(error instanceof Error ? error.message : String(error || "翻译失败"));
      }
    } finally {
      state.loading = false;
      state.controller = null;
      setControlsEnabled();
    }
  }

  function fallbackCopy(text) {
    const previous = document.activeElement;
    els.outputText.focus();
    els.outputText.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } finally {
      if (previous && typeof previous.focus === "function") previous.focus();
    }
    if (!ok) throw new Error("copy failed");
  }

  async function copyOutput() {
    const text = els.outputText.value;
    if (!text.trim()) return;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        fallbackCopy(text);
      }
    } catch (_) {
      try {
        fallbackCopy(text);
      } catch (_) {
        showError("复制失败，请手动选中译文复制。");
        return;
      }
    }
    window.clearTimeout(state.copyResetTimer);
    els.copyBtn.textContent = "已复制";
    state.copyResetTimer = window.setTimeout(() => {
      els.copyBtn.textContent = "复制译文";
    }, 1600);
  }

  function init() {
    restoreSettings();
    updateCharCount();
    setControlsEnabled();

    els.directionInputs.forEach((input) => input.addEventListener("change", persistSettings));
    els.scenario.addEventListener("change", persistSettings);
    els.tone.addEventListener("change", persistSettings);
    els.provider.addEventListener("change", persistSettings);

    els.inputText.addEventListener("input", () => {
      updateCharCount();
      if (!state.loading) clearError();
    });

    els.translateBtn.addEventListener("click", translate);
    els.stopBtn.addEventListener("click", stopTranslation);
    els.exampleBtn.addEventListener("click", loadExample);
    els.clearBtn.addEventListener("click", clearAll);
    els.copyBtn.addEventListener("click", copyOutput);

    document.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        if (!els.translateBtn.disabled) translate();
      }
    });

    loadConfig();
  }

  init();
})();

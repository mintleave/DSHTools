(() => {
  "use strict";

  const MAX_UPLOAD_HINT = 25 * 1024 * 1024;
  const ACCEPTED_TYPES = new Set(["image/png", "image/jpeg", "image/webp", "image/bmp"]);
  const ACCEPTED_EXT = /\.(png|jpe?g|webp|bmp)$/i;
  const SVG_NS = "http://www.w3.org/2000/svg";
  const SVG_FONT_FAMILY = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, Hiragino Sans GB, Segoe UI, Arial, sans-serif";
  const MEASURE_FONT_FAMILY = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Hiragino Sans GB", "Segoe UI", Arial, sans-serif';
  const DEFAULT_ANNOTATION_LIMITS = Object.freeze({
    maxCount: 60,
    maxLabelLength: 80,
    minFont: 10,
    maxFont: 300,
    defaultRatio: 0.052,
  });
  const measureCanvas = document.createElement("canvas");
  const measureContext = measureCanvas.getContext("2d");

  const els = {
    presetButtons: Array.from(document.querySelectorAll(".preset")),
    presetHint: document.getElementById("presetHint"),
    upscale: document.getElementById("upscale"),
    lineWidth: document.getElementById("lineWidth"),
    lineWidthValue: document.getElementById("lineWidthValue"),
    minKernel: document.getElementById("minKernel"),
    kernelValue: document.getElementById("kernelValue"),
    trueBlack: document.getElementById("trueBlack"),
    denoise: document.getElementById("denoise"),
    colorSmoothing: document.getElementById("colorSmoothing"),
    edgeAssist: document.getElementById("edgeAssist"),
    trim: document.getElementById("trim"),
    padding: document.getElementById("padding"),
    paddingValue: document.getElementById("paddingValue"),
    lineWidthField: document.getElementById("lineWidthField"),
    kernelField: document.getElementById("kernelField"),
    trueBlackField: document.getElementById("trueBlackField"),
    denoiseField: document.getElementById("denoiseField"),
    colorSmoothingField: document.getElementById("colorSmoothingField"),
    paddingField: document.getElementById("paddingField"),
    dropZone: document.getElementById("dropZone"),
    dropEmpty: document.getElementById("dropEmpty"),
    fileInput: document.getElementById("fileInput"),
    sourcePreview: document.getElementById("sourcePreview"),
    sourceMeta: document.getElementById("sourceMeta"),
    chooseBtn: document.getElementById("chooseBtn"),
    clearBtn: document.getElementById("clearBtn"),
    generateBtn: document.getElementById("generateBtn"),
    status: document.getElementById("status"),
    errorBox: document.getElementById("errorBox"),
    warningBox: document.getElementById("warningBox"),
    resultStage: document.getElementById("resultStage"),
    resultEmpty: document.getElementById("resultEmpty"),
    resultWrap: document.getElementById("resultWrap"),
    resultPreview: document.getElementById("resultPreview"),
    annotationLayer: document.getElementById("annotationLayer"),
    resultMeta: document.getElementById("resultMeta"),
    backgroundInputs: Array.from(document.querySelectorAll('input[name="background"]')),
    downloadPng: document.getElementById("downloadPng"),
    downloadSvg: document.getElementById("downloadSvg"),
    downloadIco: document.getElementById("downloadIco"),
    annotationHint: document.getElementById("annotationHint"),
    addAnnotationBtn: document.getElementById("addAnnotationBtn"),
    clearAnnotationsBtn: document.getElementById("clearAnnotationsBtn"),
    annotationFont: document.getElementById("annotationFont"),
    annotationFontValue: document.getElementById("annotationFontValue"),
    annotationError: document.getElementById("annotationError"),
    annotationEmpty: document.getElementById("annotationEmpty"),
    annotationList: document.getElementById("annotationList"),
    labelDialog: document.getElementById("labelDialog"),
    labelForm: document.getElementById("labelForm"),
    labelDialogContext: document.getElementById("labelDialogContext"),
    labelInput: document.getElementById("labelInput"),
    labelDialogError: document.getElementById("labelDialogError"),
    labelCancelBtn: document.getElementById("labelCancelBtn"),
    labelConfirmBtn: document.getElementById("labelConfirmBtn"),
    versionLabel: document.getElementById("versionLabel"),
  };

  const state = {
    config: null,
    preset: "color_illustration",
    imageId: null,
    filename: null,
    sourceUrl: null,
    resultId: null,
    result: null,
    dirty: false,
    busy: false,
    exporting: null,
    maxUploadBytes: MAX_UPLOAD_HINT,
    annotations: [],
    annotationFontSize: 33,
    annotationLimits: { ...DEFAULT_ANNOTATION_LIMITS },
    placing: null,
    pendingTarget: null,
    pendingIndex: null,
    drag: null,
  };

  function clamp(value, minimum, maximum) {
    return Math.min(maximum, Math.max(minimum, value));
  }

  function getPreset(id) {
    if (!state.config) return null;
    return state.config.presets.find((preset) => preset.id === id) || null;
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

  function showWarnings(warnings) {
    if (Array.isArray(warnings) && warnings.length > 0) {
      els.warningBox.textContent = warnings.join(" ");
      els.warningBox.hidden = false;
    } else {
      els.warningBox.textContent = "";
      els.warningBox.hidden = true;
    }
  }

  function clearWarnings() {
    showWarnings([]);
  }

  function setAnnotationError(message) {
    els.annotationError.textContent = message || "";
    els.annotationError.hidden = !message;
  }

  function clearAnnotationError() {
    setAnnotationError("");
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes)) return "";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  }

  function getBackground() {
    const selected = els.backgroundInputs.find((input) => input.checked);
    return selected ? selected.value : "white";
  }

  function getOptions() {
    return {
      upscale: els.upscale.value === "auto" ? "auto" : Number(els.upscale.value),
      line_width: Number(els.lineWidth.value),
      min_true_black: els.trueBlack.checked,
      min_kernel: Number(els.minKernel.value),
      denoise: els.denoise.value,
      enable_color_smoothing: els.colorSmoothing.checked,
      edge_assist: els.edgeAssist.checked,
      trim: els.trim.checked,
      padding: Number(els.padding.value),
    };
  }

  function updateRangeLabels() {
    els.lineWidthValue.textContent = els.lineWidth.value;
    els.kernelValue.textContent = els.minKernel.value;
    els.paddingValue.textContent = els.padding.value;
    els.annotationFontValue.textContent = String(state.annotationFontSize);
  }

  function syncOptionVisibility() {
    const preset = getPreset(state.preset);
    const method = preset ? preset.method : "minimum";
    const isSkeleton = method === "skeleton";
    const isMinimum = method === "minimum";
    els.lineWidthField.hidden = !isSkeleton;
    els.colorSmoothingField.hidden = !isSkeleton;
    els.kernelField.hidden = !isMinimum;
    els.trueBlackField.hidden = !isMinimum;
    els.denoiseField.hidden = !(isMinimum && els.trueBlack.checked);
    els.paddingField.hidden = !els.trim.checked;
  }

  function isResultReady() {
    return Boolean(state.resultId && state.result && !state.dirty && !state.busy && !state.exporting);
  }

  function annotationsValid() {
    return state.annotations.every((annotation) => {
      const label = annotation.label.trim();
      return label.length > 0 && label.length <= state.annotationLimits.maxLabelLength;
    });
  }

  function defaultAnnotationFontSize(width, height) {
    const limits = state.annotationLimits;
    const shortest = Math.max(1, Math.min(Number(width) || 1, Number(height) || 1));
    const size = Math.round(shortest * limits.defaultRatio);
    return clamp(size, limits.minFont, limits.maxFont);
  }

  function syncAnnotationUi() {
    const ready = isResultReady();
    const dialogPending = state.pendingIndex !== null;
    const atLimit = state.annotations.length >= state.annotationLimits.maxCount;
    els.addAnnotationBtn.disabled = !ready || dialogPending || (!state.placing && atLimit);
    els.addAnnotationBtn.textContent = state.placing ? "取消添加" : "＋ 添加标注";
    els.addAnnotationBtn.setAttribute("aria-pressed", state.placing ? "true" : "false");
    els.clearAnnotationsBtn.disabled = !ready || dialogPending || state.annotations.length === 0;
    els.annotationFont.disabled = !ready || Boolean(state.placing) || dialogPending;
    els.annotationFontValue.textContent = String(state.annotationFontSize);
    els.resultWrap.classList.toggle("is-placing", Boolean(state.placing));
    els.annotationEmpty.hidden = state.annotations.length > 0;

    if (!state.result) {
      els.annotationHint.textContent = "生成线稿后，可为线稿添加“编号圆点 + 引线 + 目标点 + 文字”的说明书式标注。";
    } else if (state.busy) {
      els.annotationHint.textContent = "正在生成线稿…";
    } else if (state.dirty) {
      els.annotationHint.textContent = "提取参数已修改。请先重新生成线稿；生成后原有标注会清空。";
    } else if (state.placing === "target") {
      els.annotationHint.textContent = "第 1 步：在右侧线稿上点击需要标注的目标位置。按 Esc 可取消。";
    } else if (state.placing === "badge") {
      els.annotationHint.textContent = "第 2 步：在右侧线稿上点击编号圆点应放的位置。按 Esc 可取消。";
    } else if (dialogPending) {
      els.annotationHint.textContent = "请在对话框中输入标注文字；取消会移除刚刚添加的标注。";
    } else if (state.annotations.length === 0) {
      els.annotationHint.textContent = "点击“添加标注”：先点击线稿上的目标位置，再点击编号圆点位置，最后输入文字。";
    } else {
      els.annotationHint.textContent = `已添加 ${state.annotations.length} 条标注。拖动编号或文字可整体移动，拖动目标小圆点可单独调整引线终点；下方列表可修改文字。`;
    }
  }

  function updateControls() {
    const busy = state.busy;
    const locked = busy || Boolean(state.exporting);
    const hasImage = Boolean(state.imageId);
    const canDownload = Boolean(state.resultId) && Boolean(state.result) && !state.dirty && !locked && annotationsValid();

    els.presetButtons.forEach((button) => {
      button.disabled = locked;
    });
    [
      els.upscale, els.lineWidth, els.minKernel, els.trueBlack, els.denoise,
      els.colorSmoothing, els.edgeAssist, els.trim, els.padding,
    ].forEach((control) => {
      control.disabled = locked;
    });
    els.backgroundInputs.forEach((input) => {
      input.disabled = locked;
    });
    els.chooseBtn.disabled = locked;
    els.clearBtn.disabled = locked || !state.sourceUrl;
    els.generateBtn.disabled = locked || !hasImage;
    els.generateBtn.textContent = busy ? "生成中…" : "生成线稿";
    els.downloadPng.disabled = !canDownload;
    els.downloadSvg.disabled = !canDownload;
    els.downloadIco.disabled = !canDownload;
    els.downloadPng.textContent = state.exporting === "png" ? "导出中…" : "下载 PNG";
    els.downloadSvg.textContent = state.exporting === "svg" ? "导出中…" : "下载 SVG";
    els.downloadIco.textContent = state.exporting === "ico" ? "导出中…" : "下载 ICO";
    syncAnnotationUi();
  }

  function restoreResultStatus() {
    if (!state.result || state.busy || state.exporting) return;
    if (state.dirty) {
      setStatus("warn", "参数已修改，点击生成线稿");
    } else if (Array.isArray(state.result.warnings) && state.result.warnings.length > 0) {
      setStatus("warn", "已生成，请检查提示");
    } else {
      setStatus("ok", "已生成");
    }
  }

  function markDirty() {
    if (state.resultId && !state.dirty) {
      state.dirty = true;
      state.placing = null;
      state.pendingTarget = null;
      setStatus("warn", "参数已修改，点击生成线稿");
      renderAnnotationOverlay();
      updateControls();
    }
  }

  function applyPresetDefaults(preset) {
    const defaults = preset.defaults;
    els.upscale.value = String(defaults.upscale);
    els.lineWidth.value = String(defaults.line_width);
    els.minKernel.value = String(defaults.min_kernel);
    els.trueBlack.checked = Boolean(defaults.min_true_black);
    els.denoise.value = defaults.denoise;
    els.colorSmoothing.checked = Boolean(defaults.enable_color_smoothing);
    els.edgeAssist.checked = Boolean(defaults.edge_assist);
    els.trim.checked = Boolean(defaults.trim);
    els.padding.value = String(defaults.padding);
    updateRangeLabels();
    syncOptionVisibility();
  }

  function selectPreset(id, applyDefaults) {
    const preset = getPreset(id) || getPreset("color_illustration");
    if (!preset) return;
    state.preset = preset.id;
    els.presetButtons.forEach((button) => {
      const active = button.dataset.preset === preset.id;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
    });
    els.presetHint.textContent = preset.summary;
    if (applyDefaults) applyPresetDefaults(preset);
    syncOptionVisibility();
    markDirty();
    updateControls();
  }

  function updateSourcePreview(file, objectUrl) {
    els.sourcePreview.src = objectUrl;
    els.sourcePreview.hidden = false;
    els.dropEmpty.hidden = true;
    els.dropZone.classList.add("has-image");
    els.sourceMeta.textContent = `${file.name} · ${formatBytes(file.size)}`;
  }

  function clearSourcePreview() {
    if (state.sourceUrl) {
      URL.revokeObjectURL(state.sourceUrl);
      state.sourceUrl = null;
    }
    els.sourcePreview.removeAttribute("src");
    els.sourcePreview.hidden = true;
    els.dropEmpty.hidden = false;
    els.dropZone.classList.remove("has-image", "dragover");
    els.sourceMeta.textContent = "未选择图片";
    els.fileInput.value = "";
  }

  function clearAnnotationOverlay() {
    els.annotationLayer.replaceChildren();
    els.annotationLayer.removeAttribute("viewBox");
    els.resultWrap.classList.remove("is-placing");
  }

  function resetAnnotations() {
    if (els.labelDialog.open) {
      els.labelDialog.close();
    }
    state.annotations = [];
    state.placing = null;
    state.pendingTarget = null;
    state.pendingIndex = null;
    state.drag = null;
    state.exporting = null;
    els.annotationList.replaceChildren();
    els.annotationEmpty.hidden = false;
    els.labelDialogError.hidden = true;
    els.labelDialogError.textContent = "";
    clearAnnotationError();
    clearAnnotationOverlay();
  }

  function clearResult() {
    resetAnnotations();
    state.resultId = null;
    state.result = null;
    state.dirty = false;
    els.resultPreview.removeAttribute("src");
    els.resultPreview.hidden = true;
    els.resultWrap.hidden = true;
    els.resultEmpty.hidden = false;
    els.resultMeta.hidden = true;
    els.resultMeta.textContent = "";
    els.resultStage.classList.remove("is-transparent");
    clearWarnings();
    clearError();
    updateControls();
  }

  function resetAll() {
    if (state.busy) return;
    clearSourcePreview();
    clearResult();
    state.imageId = null;
    state.filename = null;
    setStatus("idle", "等待导入图片");
    updateControls();
  }

  function openFilePicker() {
    if (state.busy || state.exporting) return;
    els.fileInput.click();
  }

  function fileAccepted(file) {
    if (ACCEPTED_TYPES.has(file.type)) return true;
    return (!file.type || file.type === "application/octet-stream") && ACCEPTED_EXT.test(file.name);
  }

  function readFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("无法读取该文件。"));
      reader.readAsDataURL(file);
    });
  }

  async function parseErrorResponse(response, fallback) {
    let message = fallback || `请求失败（HTTP ${response.status}）`;
    try {
      const data = await response.json();
      if (data && typeof data.error === "string") message = data.error;
    } catch (_) {
      // Keep the fallback message.
    }
    return message;
  }

  async function handleFile(file) {
    if (state.busy || state.exporting) return;
    if (!file) return;
    clearError();
    if (!fileAccepted(file)) {
      showError("仅支持 PNG、JPG、WebP、BMP 图片。");
      setStatus("error", "文件类型不支持");
      return;
    }
    if (file.size > state.maxUploadBytes) {
      showError(`图片超过 ${formatBytes(state.maxUploadBytes)} 限制，请缩小后再试。`);
      setStatus("error", "图片过大");
      return;
    }

    if (state.sourceUrl) URL.revokeObjectURL(state.sourceUrl);
    state.sourceUrl = URL.createObjectURL(file);
    state.imageId = null;
    state.filename = file.name;
    updateSourcePreview(file, state.sourceUrl);
    clearResult();
    state.resultId = null;
    state.result = null;
    state.dirty = false;
    state.busy = true;
    setStatus("busy", "正在读取图片…");
    updateControls();

    try {
      const dataUrl = await readFileAsDataUrl(file);
      const response = await fetch("/api/upload", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: file.name, data: dataUrl }),
      });
      if (!response.ok) {
        throw new Error(await parseErrorResponse(response, "图片导入失败"));
      }
      const info = await response.json();
      state.imageId = info.image_id;
      state.filename = info.filename || file.name;
      els.sourceMeta.textContent = `${state.filename} · ${info.width} × ${info.height} px · ${formatBytes(file.size)}`;
      state.busy = false;
      updateControls();
      setStatus("idle", "图片已就绪，点击生成线稿");
      await generate();
    } catch (error) {
      state.busy = false;
      updateControls();
      setStatus("error", "导入失败");
      showError(error instanceof Error ? error.message : "图片导入失败");
    }
  }

  function updateResultPreview() {
    if (!state.resultId) return;
    const background = getBackground();
    els.resultStage.classList.toggle("is-transparent", background === "transparent");
    els.resultPreview.src = `${state.result.preview_url}?bg=${background}`;
    els.resultPreview.hidden = false;
    els.resultWrap.hidden = false;
    els.resultEmpty.hidden = true;
    window.requestAnimationFrame(renderAnnotationOverlay);
  }

  async function generate() {
    if (state.busy || !state.imageId) return;
    clearError();
    clearWarnings();
    state.placing = null;
    state.pendingTarget = null;
    state.busy = true;
    setStatus("busy", "正在生成线稿…");
    updateControls();

    try {
      const response = await fetch("/api/process", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          image_id: state.imageId,
          preset: state.preset,
          options: getOptions(),
        }),
      });
      if (!response.ok) {
        throw new Error(await parseErrorResponse(response, "线稿生成失败"));
      }
      const result = await response.json();
      state.result = result;
      state.resultId = result.result_id;
      state.dirty = false;
      resetAnnotations();
      state.annotationFontSize = defaultAnnotationFontSize(result.width, result.height);
      els.annotationFont.value = String(state.annotationFontSize);
      updateResultPreview();
      const presetLabel = result.options && result.options.label ? result.options.label : "线稿";
      const parts = [
        `${result.width} × ${result.height} px`,
        `${presetLabel}`,
        `放大 ${result.upscale}×`,
        `线条覆盖率 ${(Number(result.ink_ratio) * 100).toFixed(1)}%`,
        `${(Number(result.elapsed_ms) / 1000).toFixed(1)} s`,
      ];
      els.resultMeta.textContent = parts.join(" · ");
      els.resultMeta.hidden = false;
      if (Array.isArray(result.warnings) && result.warnings.length > 0) {
        showWarnings(result.warnings);
        setStatus("warn", "已生成，请检查提示");
      } else {
        setStatus("ok", "已生成");
      }
      state.busy = false;
      updateControls();
    } catch (error) {
      state.busy = false;
      updateControls();
      setStatus("error", "生成失败");
      showError(error instanceof Error ? error.message : "线稿生成失败");
    }
  }

  function annotationMetrics(fontSize) {
    return {
      badgeRadius: Math.max(8, Math.round(fontSize * 0.62)),
      labelGap: Math.max(4, Math.round(fontSize * 0.28)),
      dotRadius: Math.max(2, Math.round(fontSize * 0.11)),
      lineWidth: Math.max(1, Math.round(fontSize * 0.06)),
      numberFontSize: Math.max(8, Math.round(fontSize * 0.82)),
      labelHalfHeight: Math.max(Math.round(fontSize * 0.62), fontSize * 0.55),
    };
  }

  function measureAnnotationLabel(label, fontSize) {
    if (!label) return 0;
    if (measureContext) {
      measureContext.font = `700 ${fontSize}px ${MEASURE_FONT_FAMILY}`;
      return measureContext.measureText(label).width;
    }
    return label.length * fontSize * 0.62;
  }

  function leaderStart(tx, ty, bx, by, textWidth, fontSize, metrics) {
    const left = bx - metrics.badgeRadius;
    const right = bx + metrics.badgeRadius + metrics.labelGap + textWidth;
    const top = by - metrics.labelHalfHeight;
    const bottom = by + metrics.labelHalfHeight;
    const margin = Math.max(2, Math.round(fontSize * 0.12));
    if (tx > right) return [right + margin, by];
    if (tx < left) return [left - margin, by];
    const clampedX = clamp(tx, left, right);
    if (ty >= by) return [clampedX, bottom + margin];
    return [clampedX, top - margin];
  }

  function svgElement(tagName, attributes, className) {
    const element = document.createElementNS(SVG_NS, tagName);
    if (className) element.setAttribute("class", className);
    Object.entries(attributes || {}).forEach(([name, value]) => {
      element.setAttribute(name, String(value));
    });
    return element;
  }

  function renderAnnotationList() {
    els.annotationList.replaceChildren();
    state.annotations.forEach((annotation, index) => {
      const row = document.createElement("li");
      row.className = "annotation-row";
      row.dataset.index = String(index);

      const number = document.createElement("span");
      number.className = "annotation-number";
      number.textContent = String(index + 1);

      const input = document.createElement("input");
      input.type = "text";
      input.className = "annotation-label-input";
      input.value = annotation.label;
      input.maxLength = state.annotationLimits.maxLabelLength;
      input.autocomplete = "off";
      input.spellcheck = false;
      input.placeholder = "输入标注文字";
      input.dataset.index = String(index);
      input.setAttribute("aria-label", `第 ${index + 1} 条标注文字`);
      input.addEventListener("input", () => {
        const item = state.annotations[index];
        if (!item) return;
        item.label = input.value;
        const trimmed = item.label.trim();
        if (!trimmed) {
          setAnnotationError(`第 ${index + 1} 条标注文字不能为空，填写后才能下载。`);
        } else if (trimmed.length > state.annotationLimits.maxLabelLength) {
          setAnnotationError(`第 ${index + 1} 条标注文字不能超过 ${state.annotationLimits.maxLabelLength} 个字符。`);
        } else {
          clearAnnotationError();
        }
        renderAnnotationOverlay();
        updateControls();
      });

      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "btn ghost annotation-delete";
      remove.textContent = "删除";
      remove.dataset.index = String(index);
      remove.setAttribute("aria-label", `删除第 ${index + 1} 条标注`);
      remove.addEventListener("click", () => deleteAnnotation(index));

      row.append(number, input, remove);
      els.annotationList.append(row);
    });
    els.annotationEmpty.hidden = state.annotations.length > 0;
  }

  function deleteAnnotation(index) {
    if (!isResultReady() || state.pendingIndex !== null) return;
    if (!state.annotations[index]) return;
    state.annotations.splice(index, 1);
    clearAnnotationError();
    renderAnnotationList();
    renderAnnotationOverlay();
    updateControls();
  }

  function clearAllAnnotations() {
    if (!isResultReady() || state.pendingIndex !== null) return;
    state.annotations = [];
    state.placing = null;
    state.pendingTarget = null;
    state.drag = null;
    clearAnnotationError();
    renderAnnotationList();
    renderAnnotationOverlay();
    updateControls();
    restoreResultStatus();
  }

  function renderAnnotationOverlay() {
    els.annotationLayer.replaceChildren();
    els.annotationLayer.removeAttribute("viewBox");
    els.resultWrap.classList.toggle("is-placing", Boolean(state.placing));
    if (!state.result) return;

    const width = Number(state.result.width);
    const height = Number(state.result.height);
    if (!(width > 0) || !(height > 0)) return;
    els.annotationLayer.setAttribute("viewBox", `0 0 ${width} ${height}`);
    els.annotationLayer.setAttribute("preserveAspectRatio", "none");

    const metrics = annotationMetrics(state.annotationFontSize);
    const displayedWidth = els.resultPreview.getBoundingClientRect().width;
    const cssScale = displayedWidth > 0 ? displayedWidth / width : 1;
    const hitPadding = Math.max(6, 12 / cssScale);

    state.annotations.forEach((annotation, index) => {
      const tx = Number(annotation.tx);
      const ty = Number(annotation.ty);
      const bx = Number(annotation.bx);
      const by = Number(annotation.by);
      const label = String(annotation.label || "");
      const textWidth = measureAnnotationLabel(label, state.annotationFontSize);
      const [startX, startY] = leaderStart(tx, ty, bx, by, textWidth, state.annotationFontSize, metrics);
      const labelX = bx + metrics.badgeRadius + metrics.labelGap;
      const group = svgElement("g", { "data-index": index }, "annotation");

      group.append(
        svgElement("line", {
          x1: startX,
          y1: startY,
          x2: tx,
          y2: ty,
          stroke: "#000000",
          "stroke-width": metrics.lineWidth,
          "stroke-linecap": "round",
        }, "annotation-leader"),
        svgElement("circle", {
          cx: tx,
          cy: ty,
          r: metrics.dotRadius + hitPadding,
          fill: "transparent",
          "data-role": "target",
          "data-index": index,
        }, "annotation-hit"),
        svgElement("circle", {
          cx: tx,
          cy: ty,
          r: metrics.dotRadius,
          fill: "#000000",
        }, "annotation-target"),
        svgElement("circle", {
          cx: bx,
          cy: by,
          r: metrics.badgeRadius,
          fill: "#000000",
        }, "annotation-badge"),
        svgElement("text", {
          x: bx,
          y: by,
          "text-anchor": "middle",
          "dominant-baseline": "central",
          fill: "#ffffff",
          "font-family": SVG_FONT_FAMILY,
          "font-size": metrics.numberFontSize,
          "font-weight": "700",
        }, "annotation-number"),
        svgElement("text", {
          x: labelX,
          y: by,
          "dominant-baseline": "central",
          fill: "#000000",
          "font-family": SVG_FONT_FAMILY,
          "font-size": state.annotationFontSize,
          "font-weight": "700",
        }, "annotation-label"),
        svgElement("rect", {
          x: bx - metrics.badgeRadius - hitPadding,
          y: by - metrics.labelHalfHeight - hitPadding,
          width: metrics.badgeRadius * 2 + metrics.labelGap + textWidth + hitPadding * 2,
          height: metrics.labelHalfHeight * 2 + hitPadding * 2,
          fill: "transparent",
          "data-role": "badge",
          "data-index": index,
        }, "annotation-hit")
      );
      group.querySelector(".annotation-number").textContent = String(index + 1);
      group.querySelector(".annotation-label").textContent = label;
      els.annotationLayer.append(group);
    });

    if (state.placing === "badge" && state.pendingTarget) {
      const { x, y } = state.pendingTarget;
      els.annotationLayer.append(
        svgElement("circle", {
          cx: x,
          cy: y,
          r: metrics.dotRadius + 2,
          fill: "none",
        }, "annotation-pending"),
        svgElement("circle", {
          cx: x,
          cy: y,
          r: Math.max(metrics.dotRadius + 8, state.annotationFontSize * 0.38),
          fill: "none",
          stroke: "currentColor",
          "stroke-width": Math.max(1, Math.round(state.annotationFontSize * 0.045)),
        }, "annotation-pending-ring")
      );
    }
  }

  function eventToNaturalPoint(event) {
    const rect = els.annotationLayer.getBoundingClientRect();
    if (!(rect.width > 0) || !(rect.height > 0) || !state.result) return null;
    const x = ((event.clientX - rect.left) / rect.width) * Number(state.result.width);
    const y = ((event.clientY - rect.top) / rect.height) * Number(state.result.height);
    return {
      x: clamp(x, 0, Number(state.result.width)),
      y: clamp(y, 0, Number(state.result.height)),
    };
  }

  function startAnnotationPlacement() {
    if (!isResultReady() || state.pendingIndex !== null) return;
    if (state.placing) {
      cancelAnnotationPlacement();
      return;
    }
    if (state.annotations.length >= state.annotationLimits.maxCount) {
      setAnnotationError(`一次最多导出 ${state.annotationLimits.maxCount} 条标注。`);
      return;
    }
    clearAnnotationError();
    state.placing = "target";
    state.pendingTarget = null;
    setStatus("warn", "添加标注：点击目标位置（Esc 取消）");
    renderAnnotationOverlay();
    updateControls();
    if (typeof els.resultStage.scrollIntoView === "function") {
      els.resultStage.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function cancelAnnotationPlacement() {
    if (!state.placing) return;
    state.placing = null;
    state.pendingTarget = null;
    renderAnnotationOverlay();
    updateControls();
    restoreResultStatus();
  }

  function handlePlacementPoint(point) {
    if (!state.placing) return;
    if (state.placing === "target") {
      state.pendingTarget = { x: point.x, y: point.y };
      state.placing = "badge";
      setStatus("warn", "添加标注：点击编号圆点位置（Esc 取消）");
      renderAnnotationOverlay();
      updateControls();
      return;
    }
    if (state.placing === "badge" && state.pendingTarget) {
      const index = state.annotations.length;
      state.annotations.push({
        label: "标注",
        tx: state.pendingTarget.x,
        ty: state.pendingTarget.y,
        bx: point.x,
        by: point.y,
      });
      state.pendingIndex = index;
      state.pendingTarget = null;
      state.placing = null;
      clearAnnotationError();
      renderAnnotationList();
      renderAnnotationOverlay();
      updateControls();
      openLabelDialog(index);
    }
  }

  function openLabelDialog(index) {
    els.labelDialogContext.textContent = `第 ${index + 1} 个编号标注。文字会显示在编号圆点右侧，确认后仍可拖动和修改。`;
    els.labelInput.value = "";
    els.labelDialogError.textContent = "";
    els.labelDialogError.hidden = true;
    setStatus("warn", "输入标注文字");
    els.labelDialog.showModal();
    window.setTimeout(() => els.labelInput.focus(), 0);
  }

  function commitPendingAnnotation() {
    const index = state.pendingIndex;
    if (index === null || !state.annotations[index]) return;
    const label = els.labelInput.value.replace(/\s+/g, " ").trim();
    if (!label) {
      els.labelDialogError.textContent = "标注文字不能为空。";
      els.labelDialogError.hidden = false;
      els.labelInput.focus();
      return;
    }
    if (label.length > state.annotationLimits.maxLabelLength) {
      els.labelDialogError.textContent = `标注文字不能超过 ${state.annotationLimits.maxLabelLength} 个字符。`;
      els.labelDialogError.hidden = false;
      els.labelInput.focus();
      return;
    }
    state.annotations[index].label = label;
    state.pendingIndex = null;
    els.labelDialogError.hidden = true;
    if (els.labelDialog.open) els.labelDialog.close();
    clearAnnotationError();
    renderAnnotationList();
    renderAnnotationOverlay();
    updateControls();
    restoreResultStatus();
  }

  function cancelPendingAnnotation() {
    const index = state.pendingIndex;
    if (index !== null && state.annotations[index]) {
      state.annotations.splice(index, 1);
    }
    state.pendingIndex = null;
    els.labelDialogError.hidden = true;
    if (els.labelDialog.open) els.labelDialog.close();
    clearAnnotationError();
    renderAnnotationList();
    renderAnnotationOverlay();
    updateControls();
    restoreResultStatus();
  }

  function handleLayerPointerDown(event) {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    if (!state.result) return;
    if (state.placing) {
      const point = eventToNaturalPoint(event);
      if (!point) return;
      event.preventDefault();
      handlePlacementPoint(point);
      return;
    }
    if (!isResultReady() || state.pendingIndex !== null) return;
    const hit = event.target && event.target.closest ? event.target.closest(".annotation-hit") : null;
    if (!hit) return;
    const index = Number(hit.dataset.index);
    const role = hit.dataset.role;
    const annotation = state.annotations[index];
    if (!annotation || (role !== "target" && role !== "badge")) return;
    const point = eventToNaturalPoint(event);
    if (!point) return;
    event.preventDefault();
    state.drag = {
      pointerId: event.pointerId,
      index,
      role,
      startX: point.x,
      startY: point.y,
      origTx: annotation.tx,
      origTy: annotation.ty,
      origBx: annotation.bx,
      origBy: annotation.by,
    };
    if (els.annotationLayer.setPointerCapture) {
      try {
        els.annotationLayer.setPointerCapture(event.pointerId);
      } catch (_) {
        // Pointer capture is an optimisation; dragging still works while the pointer stays over the image.
      }
    }
  }

  function handleLayerPointerMove(event) {
    const drag = state.drag;
    if (!drag || drag.pointerId !== event.pointerId || !state.result) return;
    const point = eventToNaturalPoint(event);
    const annotation = state.annotations[drag.index];
    if (!point || !annotation) return;
    if (!isResultReady() || state.pendingIndex !== null) return;
    const dx = point.x - drag.startX;
    const dy = point.y - drag.startY;
    if (drag.role === "target") {
      annotation.tx = clamp(drag.origTx + dx, 0, Number(state.result.width));
      annotation.ty = clamp(drag.origTy + dy, 0, Number(state.result.height));
    } else {
      annotation.bx = clamp(drag.origBx + dx, 0, Number(state.result.width));
      annotation.by = clamp(drag.origBy + dy, 0, Number(state.result.height));
    }
    event.preventDefault();
    renderAnnotationOverlay();
  }

  function handleLayerPointerUp(event) {
    if (!state.drag || state.drag.pointerId !== event.pointerId) return;
    if (els.annotationLayer.releasePointerCapture) {
      try {
        els.annotationLayer.releasePointerCapture(event.pointerId);
      } catch (_) {
        // The capture may already have been released by the browser.
      }
    }
    state.drag = null;
  }

  function fallbackExportFilename(outputFormat) {
    const source = state.filename || "lineart";
    const base = source.replace(/\.[^.]+$/, "") || "lineart";
    const suffix = formatSuffix(outputFormat, state.annotations.length > 0);
    return `${base}${suffix}.${outputFormat}`;
  }

  function formatSuffix(outputFormat, withAnnotations) {
    if (withAnnotations) return outputFormat === "ico" ? "-annotated-icon" : "-annotated";
    return outputFormat === "ico" ? "-icon" : "-lineart";
  }

  function filenameFromDisposition(header, outputFormat) {
    if (header) {
      const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(header);
      if (utf8) {
        try {
          return decodeURIComponent(utf8[1].trim().replace(/^"|"$/g, ""));
        } catch (_) {
          // Fall back to the plain filename or client-side name.
        }
      }
      const plain = /filename="([^"]+)"/i.exec(header);
      if (plain) return plain[1];
    }
    return fallbackExportFilename(outputFormat);
  }

  async function exportResult(outputFormat) {
    if (state.busy || state.exporting || state.dirty || !state.resultId) return;
    if (!annotationsValid()) {
      const badIndex = state.annotations.findIndex((annotation) => !annotation.label.trim());
      setAnnotationError(badIndex >= 0
        ? `第 ${badIndex + 1} 条标注文字不能为空，填写后才能下载。`
        : "请检查标注文字后再导出。");
      return;
    }
    clearError();
    state.exporting = outputFormat;
    updateControls();
    setStatus("busy", `正在导出 ${outputFormat.toUpperCase()}…`);
    try {
      const response = await fetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          result_id: state.resultId,
          format: outputFormat,
          background: getBackground(),
          annotations: state.annotations.map((annotation) => ({
            label: annotation.label,
            tx: annotation.tx,
            ty: annotation.ty,
            bx: annotation.bx,
            by: annotation.by,
          })),
          font_size: state.annotationFontSize,
        }),
      });
      if (!response.ok) {
        throw new Error(await parseErrorResponse(response, "导出失败"));
      }
      const blob = await response.blob();
      const filename = filenameFromDisposition(response.headers.get("Content-Disposition"), outputFormat);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.rel = "noopener";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1500);
      state.exporting = null;
      updateControls();
      restoreResultStatus();
    } catch (error) {
      state.exporting = null;
      updateControls();
      setStatus("error", "导出失败");
      showError(error instanceof Error ? error.message : "导出失败");
    }
  }

  function bindOptionControl(control, eventName) {
    control.addEventListener(eventName, () => {
      updateRangeLabels();
      syncOptionVisibility();
      markDirty();
      updateControls();
    });
  }

  function updateAnnotationLimits() {
    const config = state.config && state.config.annotations;
    if (!config) return;
    const font = config.font_size || {};
    state.annotationLimits = {
      maxCount: Number(config.max_count) || DEFAULT_ANNOTATION_LIMITS.maxCount,
      maxLabelLength: Number(config.max_label_length) || DEFAULT_ANNOTATION_LIMITS.maxLabelLength,
      minFont: Number(font.min) || DEFAULT_ANNOTATION_LIMITS.minFont,
      maxFont: Number(font.max) || DEFAULT_ANNOTATION_LIMITS.maxFont,
      defaultRatio: Number(font.default_ratio) || DEFAULT_ANNOTATION_LIMITS.defaultRatio,
    };
    els.annotationFont.min = String(state.annotationLimits.minFont);
    els.annotationFont.max = String(state.annotationLimits.maxFont);
    state.annotationFontSize = clamp(
      state.annotationFontSize,
      state.annotationLimits.minFont,
      state.annotationLimits.maxFont
    );
    els.annotationFont.value = String(state.annotationFontSize);
    els.annotationFontValue.textContent = String(state.annotationFontSize);
  }

  async function loadConfig() {
    try {
      const response = await fetch("/api/config", { cache: "no-store" });
      if (!response.ok) throw new Error(`配置接口返回 HTTP ${response.status}`);
      state.config = await response.json();
      if (state.config.limits && Number.isFinite(Number(state.config.limits.max_upload_bytes))) {
        state.maxUploadBytes = Number(state.config.limits.max_upload_bytes);
      }
      if (state.config.version) els.versionLabel.textContent = `v${state.config.version}`;
      updateAnnotationLimits();
      selectPreset(state.config.default_preset || "color_illustration", true);
    } catch (error) {
      els.versionLabel.textContent = "v?";
      setStatus("error", "配置读取失败");
      showError(error instanceof Error ? error.message : "无法读取配置，请确认本地服务正在运行。");
    }
    updateControls();
  }

  function init() {
    els.presetButtons.forEach((button) => {
      button.addEventListener("click", () => selectPreset(button.dataset.preset, true));
    });
    bindOptionControl(els.upscale, "change");
    bindOptionControl(els.denoise, "change");
    bindOptionControl(els.trueBlack, "change");
    bindOptionControl(els.colorSmoothing, "change");
    bindOptionControl(els.edgeAssist, "change");
    bindOptionControl(els.trim, "change");
    bindOptionControl(els.lineWidth, "input");
    bindOptionControl(els.minKernel, "input");
    bindOptionControl(els.padding, "input");

    els.backgroundInputs.forEach((input) => {
      input.addEventListener("change", () => {
        updateResultPreview();
      });
    });

    els.chooseBtn.addEventListener("click", openFilePicker);
    els.clearBtn.addEventListener("click", resetAll);
    els.generateBtn.addEventListener("click", generate);
    els.downloadPng.addEventListener("click", () => exportResult("png"));
    els.downloadSvg.addEventListener("click", () => exportResult("svg"));
    els.downloadIco.addEventListener("click", () => exportResult("ico"));

    els.addAnnotationBtn.addEventListener("click", startAnnotationPlacement);
    els.clearAnnotationsBtn.addEventListener("click", clearAllAnnotations);
    els.annotationFont.addEventListener("input", () => {
      state.annotationFontSize = clamp(
        Number(els.annotationFont.value),
        state.annotationLimits.minFont,
        state.annotationLimits.maxFont
      );
      els.annotationFontValue.textContent = String(state.annotationFontSize);
      renderAnnotationOverlay();
    });
    els.labelForm.addEventListener("submit", (event) => {
      event.preventDefault();
      commitPendingAnnotation();
    });
    els.labelCancelBtn.addEventListener("click", cancelPendingAnnotation);
    els.labelDialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      cancelPendingAnnotation();
    });

    els.annotationLayer.addEventListener("pointerdown", handleLayerPointerDown);
    els.annotationLayer.addEventListener("pointermove", handleLayerPointerMove);
    els.annotationLayer.addEventListener("pointerup", handleLayerPointerUp);
    els.annotationLayer.addEventListener("pointercancel", handleLayerPointerUp);
    els.resultPreview.addEventListener("load", () => renderAnnotationOverlay());
    window.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && state.placing) {
        event.preventDefault();
        cancelAnnotationPlacement();
      }
    });
    if ("ResizeObserver" in window) {
      const observer = new ResizeObserver(() => {
        if (state.result) renderAnnotationOverlay();
      });
      observer.observe(els.resultWrap);
    } else {
      window.addEventListener("resize", () => {
        if (state.result) renderAnnotationOverlay();
      });
    }

    els.dropZone.addEventListener("click", (event) => {
      if (event.target === els.fileInput) return;
      openFilePicker();
    });
    els.dropZone.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openFilePicker();
      }
    });
    els.fileInput.addEventListener("change", () => {
      const file = els.fileInput.files && els.fileInput.files[0];
      els.fileInput.value = "";
      if (file) handleFile(file);
    });

    ["dragenter", "dragover"].forEach((type) => {
      els.dropZone.addEventListener(type, (event) => {
        event.preventDefault();
        if (state.busy || state.exporting) return;
        if (event.dataTransfer && Array.from(event.dataTransfer.types || []).includes("Files")) {
          els.dropZone.classList.add("dragover");
        }
      });
    });
    els.dropZone.addEventListener("dragleave", (event) => {
      if (!els.dropZone.contains(event.relatedTarget)) {
        els.dropZone.classList.remove("dragover");
      }
    });
    els.dropZone.addEventListener("drop", (event) => {
      event.preventDefault();
      els.dropZone.classList.remove("dragover");
      if (state.busy || state.exporting) return;
      const files = event.dataTransfer && event.dataTransfer.files;
      if (files && files.length > 0) handleFile(files[0]);
    });
    ["dragover", "drop"].forEach((type) => {
      window.addEventListener(type, (event) => event.preventDefault());
    });

    updateRangeLabels();
    updateControls();
    loadConfig();
  }

  init();
})();

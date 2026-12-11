(function () {
  const STR = {
    en: {
      langName: "中文",
      eyebrow: "Host desk",
      setupTitle: "Set the host PIN",
      setupHelp: "Choose a PIN before anyone else opens this page. Players never see results.",
      labelTitle: "Game title",
      labelPin: "Host PIN",
      labelPin2: "Confirm PIN",
      setupGo: "Open the host desk",
      loginTitle: "Host desk",
      loginHelp: "Enter the PIN to see photos and the ranking.",
      labelLogin: "Host PIN",
      loginGo: "Unlock",
      joinTitle: "Join code",
      joinHelp: "Project this when people are still sending photos.",
      copy: "Copy link",
      copied: "Copied",
      hide: "Hide ranking",
      show: "Show ranking",
      labelRename: "Game title",
      saveTitle: "Save title",
      refTitle: "Reference pose",
      refHelp: "One full-body photo. Changing it clears the ranking.",
      upload: "Upload pose",
      uploading: "Reading the pose…",
      clearEntries: "Clear ranking",
      clearAll: "Reset pose",
      labelNewpin: "New PIN",
      savePin: "Change PIN",
      lock: "Lock",
      results: "Ranking",
      empty: "No photos yet. Show the join code and let people send a pose.",
      reference: "Reference",
      you: "Player",
      mirror: "Counted with left and right swapped.",
      remove: "Remove",
      confirmClear: "Clear every saved photo and the ranking?",
      confirmReset: "Remove the reference pose and the ranking?",
      confirmRef: "A new pose clears the current ranking. Continue?",
      pinMismatch: "The two PINs don't match.",
      pinShort: "Use 4 to 32 characters.",
      pinSaved: "PIN updated.",
      titleSaved: "Title saved.",
      removed: "Removed.",
      network: "The page lost the party computer.",
      unauthorised: "That PIN doesn't match.",
      locked: "Too many tries. Wait a minute.",
      no_person: "No person found. Use a full-body photo of one person.",
      partial: "The arms and legs need to be in frame. Everyone is compared with this pose.",
      bad_image: "Couldn't read that file. Use a JPEG, PNG, or HEIC.",
      invalid: "Check that field and try again.",
      localhost: "You opened this on this computer. Phones should use the link above, not localhost.",
      close: "Close match",
      off: "A bit off",
      different: "Different",
      howTitle: "How the percentage works",
      howBody: "100% is the same pose. The reference photo compared with itself is 100%. Both bodies are lined up on the hips and scaled to the same torso size, so standing somewhere else in the frame does not change the result. Arms, legs, and torso are compared by angle and by where the joints sit. A mirror copy, with left and right swapped, still counts if it is closer. A close copy stays high. A clearly different pose falls much lower. 1% is the floor. A photo with no usable pose is rejected and is not given a number. Clothes, face, and background are ignored. The result is the pose in the flat photo, so the camera angle matters.",
      toast: "New photo from",
    },
    zh: {
      langName: "EN",
      eyebrow: "司儀台",
      setupTitle: "先設司儀密碼",
      setupHelp: "未有人開呢頁之前設好密碼。參加者唔會見到結果。",
      labelTitle: "遊戲名稱",
      labelPin: "司儀密碼",
      labelPin2: "再入一次",
      setupGo: "打開司儀台",
      loginTitle: "司儀台",
      loginHelp: "入密碼先會見到相片同排名。",
      labelLogin: "司儀密碼",
      loginGo: "解鎖",
      joinTitle: "入場碼",
      joinHelp: "大家仲交緊相嗰陣，可以將呢個投影出嚟。",
      copy: "複製連結",
      copied: "複製咗",
      hide: "收起排名",
      show: "顯示排名",
      labelRename: "遊戲名稱",
      saveTitle: "儲存名稱",
      refTitle: "參考姿勢",
      refHelp: "一張全身相。換姿勢會清走排名。",
      upload: "上載姿勢",
      uploading: "讀緊個姿勢…",
      clearEntries: "清空排名",
      clearAll: "重置姿勢",
      labelNewpin: "新密碼",
      savePin: "更改密碼",
      lock: "上鎖",
      results: "排名",
      empty: "未有相片。展示入場碼，等大家交姿勢。",
      reference: "參考",
      you: "參加者",
      mirror: "左右調轉都計咗，因為咁先更接近。",
      remove: "移除",
      confirmClear: "清走全部已存相片同排名？",
      confirmReset: "移走參考姿勢同排名？",
      confirmRef: "換新姿勢會清走而家嘅排名。繼續？",
      pinMismatch: "兩次密碼唔同。",
      pinShort: "請用 4 至 32 個字。",
      pinSaved: "密碼已更新。",
      titleSaved: "名稱已儲存。",
      removed: "已移除。",
      network: "同派對電腦斷咗線。",
      unauthorised: "密碼唔啱。",
      locked: "試太多次。等一分鐘。",
      no_person: "搵唔到人。請用一個人嘅全身相。",
      partial: "手同腳都要入鏡。之後每個人都同呢張相比較。",
      bad_image: "讀唔到呢張相。請用 JPEG、PNG 或 HEIC。",
      invalid: "請檢查再試。",
      localhost: "你而家係喺呢部電腦開。電話要用上面條連結，唔好用 localhost。",
      close: "接近",
      off: "有啲偏差",
      different: "差好遠",
      howTitle: "百分比點計",
      howBody: "100% 代表同一個姿勢。參考相同自己比較就係 100%。兩個人都會對齊個髖，再按軀幹長度縮放，所以企喺相入面唔同位置都冇影響。比較手、腳同軀幹嘅角度，同埋關節位置。左右反轉如果更接近，都會當佢中。抄得似會高分，姿勢明顯唔同就會低好多。最低顯示 1%。搵唔到可用姿勢就唔會出數字。衫、臉同背景都唔計。分數係平面相入面嘅姿勢，拍攝角度會有影響。",
      toast: "新相片：",
    },
  };

  const BONES = [
    [11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
    [11, 23], [12, 24], [23, 24],
    [23, 25], [25, 27], [24, 26], [26, 28],
    [27, 31], [28, 32],
  ];

  let lang = localStorage.getItem("posePartyLang") === "zh" ? "zh" : "en";
  let state = null;
  let selectedId = null;
  let knownIds = new Set();
  let joinOnly = false;
  let pollTimer = 0;
  let boardSig = "";
  let announce = false;

  const $ = (id) => document.getElementById(id);

  function t(key) {
    return (STR[lang] && STR[lang][key]) || STR.en[key] || key;
  }

  function applyStatic() {
    document.documentElement.lang = lang === "zh" ? "zh-Hant" : "en";
    $("lang").textContent = t("langName");
    $("eyebrow").textContent = t("eyebrow");
    $("setup-title").textContent = t("setupTitle");
    $("setup-help").textContent = t("setupHelp");
    $("label-title").textContent = t("labelTitle");
    $("label-pin").textContent = t("labelPin");
    $("label-pin2").textContent = t("labelPin2");
    $("setup-go").textContent = t("setupGo");
    $("login-title").textContent = t("loginTitle");
    $("login-help").textContent = t("loginHelp");
    $("label-login").textContent = t("labelLogin");
    $("login-go").textContent = t("loginGo");
    $("join-title").textContent = t("joinTitle");
    $("join-help").textContent = t("joinHelp");
    $("copy-url").textContent = t("copy");
    $("toggle-board").textContent = joinOnly ? t("show") : t("hide");
    $("label-rename").textContent = t("labelRename");
    $("save-title").textContent = t("saveTitle");
    $("ref-title").textContent = t("refTitle");
    $("ref-help").textContent = t("refHelp");
    $("pick-ref").textContent = t("upload");
    $("clear-entries").textContent = t("clearEntries");
    $("clear-all").textContent = t("clearAll");
    $("label-newpin").textContent = t("labelNewpin");
    $("save-pin").textContent = t("savePin");
    $("lock").textContent = t("lock");
    $("results-title").textContent = t("results");
    $("empty").textContent = t("empty");
    $("how-title").textContent = t("howTitle");
    $("how-body").textContent = t("howBody");
    $("qr").alt = t("joinTitle");
    localStorage.setItem("posePartyLang", lang);
  }

  function show(which) {
    $("setup").classList.toggle("hidden", which !== "setup");
    $("login").classList.toggle("hidden", which !== "login");
    $("desk").classList.toggle("hidden", which !== "desk");
  }

  async function api(path, body) {
    const res = await fetch(path, {
      method: body ? "POST" : "GET",
      headers: body ? { "Content-Type": "application/json", "X-Pose-Host": "1" } : {},
      body: body ? JSON.stringify(body) : undefined,
      credentials: "same-origin",
      cache: "no-store",
    });
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && path !== "/api/host/login") {
      stopPoll();
      show("login");
    }
    return { ok: res.ok, status: res.status, data };
  }

  function errText(code) {
    return t(code) || t("network");
  }

  function scoreClass(score) {
    if (score >= 80) return "high";
    if (score >= 50) return "mid";
    return "low";
  }

  function vis(lm) {
    return lm && lm.length >= 3 && lm[2] >= 0.55;
  }

  function paint(canvas, img, landmarks, closeness) {
    const parentW = canvas.parentElement ? canvas.parentElement.clientWidth : 0;
    const maxW = parentW > 40 ? parentW : 320;
    const maxH = 460;
    const scale = Math.min(maxW / img.naturalWidth, maxH / img.naturalHeight, 1);
    const w = Math.max(1, Math.round(img.naturalWidth * scale));
    const h = Math.max(1, Math.round(img.naturalHeight * scale));
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    canvas.style.width = w + "px";
    canvas.style.height = h + "px";
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.drawImage(img, 0, 0, w, h);
    if (!landmarks) return;
    const pt = (i) => [landmarks[i][0] * w, landmarks[i][1] * h];
    const colorOf = (i) => {
      if (!closeness) return "#f0c56a";
      const c = Number(closeness[String(i)]);
      if (!Number.isFinite(c)) return "rgba(255,246,234,0.55)";
      if (c >= 0.75) return "#f0c56a";
      if (c >= 0.45) return "#ffb15a";
      return "#ff5d78";
    };
    ctx.lineWidth = Math.max(3, w / 140);
    ctx.lineCap = "round";
    BONES.forEach(([a, b]) => {
      if (!vis(landmarks[a]) || !vis(landmarks[b])) return;
      ctx.strokeStyle = closeness ? colorOf(b) : "#f0c56a";
      ctx.beginPath();
      ctx.moveTo(...pt(a));
      ctx.lineTo(...pt(b));
      ctx.stroke();
    });
    if (vis(landmarks[11]) && vis(landmarks[12]) && vis(landmarks[0])) {
      const ax = (landmarks[11][0] + landmarks[12][0]) / 2 * w;
      const ay = (landmarks[11][1] + landmarks[12][1]) / 2 * h;
      ctx.strokeStyle = closeness ? colorOf(0) : "#f0c56a";
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(...pt(0));
      ctx.stroke();
    }
    landmarks.forEach((lm, i) => {
      if (!vis(lm)) return;
      if (i > 10 && ![11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28].includes(i)) return;
      const [x, y] = pt(i);
      ctx.beginPath();
      ctx.fillStyle = colorOf(i);
      ctx.arc(x, y, Math.max(4, w / 90), 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function loadImage(url) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = reject;
      img.src = url;
    });
  }

  async function drawCompare(entry) {
    const box = $("compare");
    box.replaceChildren();
    if (!state || !state.reference || !entry) return;
    const head = document.createElement("div");
    head.className = "compare-head";
    const leftLabel = document.createElement("div");
    leftLabel.textContent = t("reference");
    const rightLabel = document.createElement("div");
    rightLabel.className = "compare-who";
    const name = document.createElement("span");
    name.textContent = entry.name;
    const pct = document.createElement("span");
    pct.className = "score-xl";
    pct.textContent = entry.score + "%";
    rightLabel.append(name, pct);
    head.append(leftLabel, rightLabel);

    const photos = document.createElement("div");
    photos.className = "compare-photos";
    const left = document.createElement("figure");
    const right = document.createElement("figure");
    const canvasL = document.createElement("canvas");
    const canvasR = document.createElement("canvas");
    left.append(canvasL);
    right.append(canvasR);
    photos.append(left, right);
    box.append(head, photos);
    if (entry.mirrored) {
      const note = document.createElement("p");
      note.className = "muted span-2";
      note.textContent = t("mirror");
      box.append(note);
    }
    const legend = document.createElement("p");
    legend.className = "legend span-2";
    [["close", "close"], ["off", "off"], ["different", "different"]].forEach(([swatch, key]) => {
      const span = document.createElement("span");
      const sw = document.createElement("i");
      sw.className = "swatch " + swatch;
      span.append(sw, document.createTextNode(t(key)));
      legend.append(span);
    });
    box.append(legend);
    try {
      const [refImg, playerImg] = await Promise.all([
        loadImage(state.reference.url),
        loadImage(entry.photoUrl),
      ]);
      paint(canvasL, refImg, state.reference.landmarks, null);
      paint(canvasR, playerImg, entry.landmarks, entry.closeness);
    } catch (err) {
      /* The next poll redraws if the photo is ready. */
    }
  }

  function renderBoard() {
    const list = $("board");
    const entries = (state && state.entries) || [];
    $("empty").classList.toggle("hidden", entries.length > 0 || joinOnly);
    const sig = entries.map((e) => e.id + ":" + e.score + ":" + (e.mirrored ? "m" : "")).join("|")
      + "#" + selectedId + "#" + lang + "#" + (joinOnly ? "join" : "board")
      + "#" + ((state && state.reference && state.reference.url) || "");
    if (sig === boardSig) return;
    boardSig = sig;
    if (joinOnly) {
      list.replaceChildren();
      $("compare").replaceChildren();
      return;
    }
    if (!entries.length) {
      list.replaceChildren();
      $("compare").replaceChildren();
      selectedId = null;
      return;
    }
    if (!entries.some((e) => e.id === selectedId)) selectedId = entries[0].id;
    list.replaceChildren();
    entries.forEach((entry, index) => {
      const li = document.createElement("li");
      if (entry.id === selectedId) li.classList.add("selected");
      const rank = document.createElement("span");
      rank.className = "rank";
      rank.textContent = String(index + 1);
      const img = document.createElement("img");
      img.className = "thumb";
      img.alt = "";
      img.src = entry.photoUrl;
      const who = document.createElement("div");
      const nm = document.createElement("div");
      nm.className = "who";
      nm.textContent = entry.name;
      const when = document.createElement("div");
      when.className = "when";
      const at = new Date(entry.createdAt);
      when.textContent = Number.isNaN(at.getTime()) ? "" : at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      who.append(nm, when);
      const pct = document.createElement("div");
      pct.className = "pct " + scoreClass(entry.score);
      pct.textContent = entry.score + "%";
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "remove";
      remove.textContent = t("remove");
      remove.addEventListener("click", async (event) => {
        event.stopPropagation();
        const res = await api("/api/host/entries/delete", { id: entry.id });
        if (res.ok) await refresh();
      });
      li.append(rank, img, who, pct, remove);
      li.addEventListener("click", () => {
        selectedId = entry.id;
        renderBoard();
      });
      list.append(li);
    });
    const selected = entries.find((e) => e.id === selectedId);
    drawCompare(selected);
  }

  function renderDesk() {
    if (!state) return;
    $("game-title").textContent = state.title;
    document.title = t("eyebrow") + " · " + state.title;
    if (document.activeElement !== $("title-input")) $("title-input").value = state.title;
    $("player-url").textContent = state.playerUrl;
    $("qr").src = "/api/host/qr.png?u=" + encodeURIComponent(state.playerUrl);
    $("lan-note").textContent = state.openedOnLocalhost ? t("localhost") : "";
    if (state.reference) {
      $("ref-mini").src = state.reference.url;
      $("ref-mini").classList.remove("hidden");
    } else {
      $("ref-mini").classList.add("hidden");
    }
    const fresh = [];
    (state.entries || []).forEach((entry) => {
      if (!knownIds.has(entry.id)) fresh.push(entry);
    });
    knownIds = new Set((state.entries || []).map((e) => e.id));
    if (announce && fresh.length && !joinOnly) {
      const top = fresh.slice().sort((a, b) => b.score - a.score)[0];
      $("toast").textContent = t("toast") + " " + top.name + " · " + top.score + "%";
    }
    renderBoard();
  }

  async function refresh() {
    const res = await api("/api/host/state");
    if (!res.ok) return;
    state = res.data;
    renderDesk();
  }

  function startPoll() {
    stopPoll();
    pollTimer = setInterval(refresh, 2000);
  }

  function stopPoll() {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = 0;
  }

  async function boot() {
    applyStatic();
    const res = await api("/api/host/session");
    if (!res.ok) {
      show("login");
      return;
    }
    if (res.data.setupRequired) show("setup");
    else if (res.data.authenticated) {
      show("desk");
      announce = false;
      await refresh();
      announce = true;
      $("toast").textContent = "";
      startPoll();
    } else show("login");
  }

  $("lang").addEventListener("click", () => {
    lang = lang === "en" ? "zh" : "en";
    boardSig = "";
    applyStatic();
    if (state) renderDesk();
  });

  $("setup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const pin = $("setup-pin").value;
    const title = $("setup-game").value.trim();
    if (pin !== $("setup-pin2").value) {
      $("setup-alert").textContent = t("pinMismatch");
      return;
    }
    if (pin.trim().length < 4) {
      $("setup-alert").textContent = t("pinShort");
      return;
    }
    const res = await api("/api/host/setup", { pin, title });
    if (!res.ok) {
      $("setup-alert").textContent = errText(res.data.error || "invalid");
      return;
    }
    show("desk");
    announce = false;
    await refresh();
    announce = true;
    startPoll();
  });

  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const res = await api("/api/host/login", { pin: $("login-pin").value });
    if (!res.ok) {
      $("login-alert").textContent = errText(res.data.error || "unauthorised");
      return;
    }
    $("login-alert").textContent = "";
    show("desk");
    announce = false;
    await refresh();
    announce = true;
    $("toast").textContent = "";
    startPoll();
  });

  $("copy-url").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(state ? state.playerUrl : "");
      $("copy-url").textContent = t("copied");
      setTimeout(() => { $("copy-url").textContent = t("copy"); }, 1200);
    } catch (err) {
      $("desk-alert").textContent = state ? state.playerUrl : "";
    }
  });

  $("toggle-board").addEventListener("click", () => {
    joinOnly = !joinOnly;
    document.body.classList.toggle("join-only", joinOnly);
    $("toggle-board").textContent = joinOnly ? t("show") : t("hide");
    if (state) renderBoard();
  });

  $("save-title").addEventListener("click", async () => {
    const res = await api("/api/host/title", { title: $("title-input").value });
    $("desk-alert").textContent = res.ok ? t("titleSaved") : errText(res.data.error || "invalid");
    if (res.ok) await refresh();
  });

  $("pick-ref").addEventListener("click", () => $("ref-file").click());
  $("ref-file").addEventListener("change", async () => {
    const file = $("ref-file").files[0];
    $("ref-file").value = "";
    if (!file) return;
    if (state && state.entries && state.entries.length && !window.confirm(t("confirmRef"))) return;
    $("pick-ref").disabled = true;
    $("pick-ref").textContent = t("uploading");
    $("ref-alert").textContent = "";
    try {
      const dataUrl = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(new Error("read"));
        reader.readAsDataURL(file);
      });
      const image = String(dataUrl).split(",")[1] || "";
      const res = await api("/api/host/reference", { image });
      if (!res.ok) $("ref-alert").textContent = errText(res.data.error || "bad_image");
      else await refresh();
    } catch (err) {
      $("ref-alert").textContent = t("network");
    } finally {
      $("pick-ref").disabled = false;
      $("pick-ref").textContent = t("upload");
    }
  });

  $("clear-entries").addEventListener("click", async () => {
    if (!window.confirm(t("confirmClear"))) return;
    const res = await api("/api/host/reset", { scope: "entries" });
    $("desk-alert").textContent = res.ok ? t("removed") : t("network");
    if (res.ok) await refresh();
  });

  $("clear-all").addEventListener("click", async () => {
    if (!window.confirm(t("confirmReset"))) return;
    const res = await api("/api/host/reset", { scope: "all" });
    $("desk-alert").textContent = res.ok ? t("removed") : t("network");
    if (res.ok) await refresh();
  });

  $("pin-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const pin = $("new-pin").value;
    if (pin.trim().length < 4) {
      $("desk-alert").textContent = t("pinShort");
      return;
    }
    const res = await api("/api/host/pin", { pin });
    $("desk-alert").textContent = res.ok ? t("pinSaved") : errText(res.data.error || "invalid");
    if (res.ok) $("new-pin").value = "";
  });

  $("lock").addEventListener("click", async () => {
    stopPoll();
    await api("/api/host/logout", {});
    state = null;
    show("login");
  });

  boot();
})();

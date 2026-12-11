/* Sends a name and a photo. Nothing on this page measures or reveals a result. */
(function () {
  const STR = {
    en: {
      langName: "中文",
      eyebrow: "Annual party",
      waitingTitle: "Almost time",
      waiting: "Waiting for the host to put the pose up. Keep this page open.",
      copy: "Copy this pose",
      hint: "Match the body pose in the photo. One person, head to feet in frame.",
      name: "Name or nickname",
      namePh: "What should the host call you?",
      take: "Take photo",
      choose: "Choose photo",
      yourPhoto: "Your photo",
      change: "Change photo",
      send: "Send to the host",
      sending: "Sending…",
      privacy: "Your photo stays on the party computer until the host clears the game.",
      doneTitle: "You're in",
      doneBody: "The host has your photo. Enjoy the party.",
      again: "Send another",
      needName: "Add a name or nickname first.",
      tooBig: "That photo is too large. Try another one.",
      no_person: "No person found in that photo. Send a full-body picture of one person.",
      partial: "The body is cut off. Step back so your head, arms, and legs are all in frame.",
      no_reference: "The host hasn't posted a pose yet. Wait a moment and try again.",
      bad_image: "That file couldn't be read. Use a JPEG, PNG, or HEIC photo.",
      name_error: "Add a name or nickname first.",
      network: "Can't reach the party computer. Join the same Wi-Fi as the host.",
      updated: "The host posted a new pose.",
      refAlt: "Pose to copy",
    },
    zh: {
      langName: "EN",
      eyebrow: "週年派對",
      waitingTitle: "就快開始",
      waiting: "等緊司儀放個姿勢出嚟。留喺呢頁就得。",
      copy: "跟住呢個姿勢",
      hint: "影到全身，一個人，由頭到腳都入鏡。",
      name: "名字或綽號",
      namePh: "司儀點稱呼你？",
      take: "拍照",
      choose: "揀相",
      yourPhoto: "你張相",
      change: "換一張",
      send: "交俾司儀",
      sending: "送出緊…",
      privacy: "相片只會留喺派對部電腦，司儀清場之後就會刪。",
      doneTitle: "收到喇",
      doneBody: "司儀已經收到你張相。今晚玩得開心。",
      again: "再交一張",
      needName: "請先填名字或綽號。",
      tooBig: "張相太大，試下另一張。",
      no_person: "張相搵唔到人。請交一張一個人嘅全身相。",
      partial: "個身入鏡唔夠。退後少少，等頭、手同腳都見到。",
      no_reference: "司儀未放個姿勢出嚟。等一陣再試。",
      bad_image: "讀唔到呢張相。請用 JPEG、PNG 或 HEIC。",
      name_error: "請先填名字或綽號。",
      network: "連唔到派對部電腦。請用同司儀一樣嘅 Wi-Fi。",
      updated: "司儀換咗個新姿勢。",
      refAlt: "要跟嘅姿勢",
    },
  };

  let lang = localStorage.getItem("posePartyLang") === "zh" ? "zh" : "en";
  let photo = null;
  let previewUrl = "";
  let referenceUrl = null;
  let sending = false;

  const $ = (id) => document.getElementById(id);

  function t(key) {
    return STR[lang][key] || STR.en[key] || key;
  }

  function applyLang() {
    document.documentElement.lang = lang === "zh" ? "zh-Hant" : "en";
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      node.textContent = t(node.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
      node.placeholder = t(node.dataset.i18nPlaceholder);
    });
    $("reference").alt = t("refAlt");
    $("lang").textContent = t("langName");
    localStorage.setItem("posePartyLang", lang);
  }

  function showAlert(key) {
    $("form-alert").textContent = key ? t(key) : "";
  }

  function setPhoto(file) {
    if (!file) return;
    if (file.size > 8 * 1024 * 1024) {
      showAlert("tooBig");
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    photo = file;
    previewUrl = URL.createObjectURL(file);
    $("preview-img").src = previewUrl;
    $("preview").classList.remove("hidden");
    showAlert("");
  }

  function clearPhoto() {
    photo = null;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = "";
    $("preview").classList.add("hidden");
    $("preview-img").removeAttribute("src");
    $("camera").value = "";
    $("library").value = "";
  }

  function showPlay() {
    $("done").classList.add("hidden");
    $("play").classList.remove("hidden");
  }

  function showDone() {
    clearPhoto();
    showAlert("");
    $("play").classList.add("hidden");
    $("done").classList.remove("hidden");
  }

  async function fileToBase64(file) {
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error("read"));
      reader.readAsDataURL(file);
    });
    const comma = String(dataUrl).indexOf(",");
    return comma >= 0 ? String(dataUrl).slice(comma + 1) : String(dataUrl);
  }

  async function refreshPublic() {
    let data;
    try {
      const res = await fetch("/api/public", { cache: "no-store" });
      data = await res.json();
    } catch (err) {
      return;
    }
    if (data.title) {
      $("game-title").textContent = data.title;
      document.title = data.title;
    }
    const waiting = !data.referenceReady;
    $("waiting").classList.toggle("hidden", !waiting);
    $("ready").classList.toggle("hidden", waiting);
    if (data.referenceUrl && data.referenceUrl !== referenceUrl) {
      if (referenceUrl) $("updated").textContent = t("updated");
      referenceUrl = data.referenceUrl;
      $("reference").src = data.referenceUrl;
    }
  }

  $("lang").addEventListener("click", () => {
    lang = lang === "en" ? "zh" : "en";
    applyLang();
  });

  $("take").addEventListener("click", () => $("camera").click());
  $("choose").addEventListener("click", () => $("library").click());
  $("camera").addEventListener("change", () => setPhoto($("camera").files[0]));
  $("library").addEventListener("change", () => setPhoto($("library").files[0]));
  $("change").addEventListener("click", () => {
    clearPhoto();
    $("library").click();
  });

  $("name").value = localStorage.getItem("posePartyName") || "";
  $("name").addEventListener("input", () => {
    localStorage.setItem("posePartyName", $("name").value);
  });

  $("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (sending) return;
    const name = $("name").value.trim();
    if (!name) {
      showAlert("needName");
      $("name").focus();
      return;
    }
    if (!photo) {
      showAlert("bad_image");
      return;
    }
    sending = true;
    $("send").disabled = true;
    $("send").textContent = t("sending");
    showAlert("");
    try {
      const image = await fileToBase64(photo);
      const res = await fetch("/api/entries", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Pose-Party": "1" },
        body: JSON.stringify({ name, image }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) {
        showAlert(data.error || "network");
        return;
      }
      showDone();
    } catch (err) {
      showAlert("network");
    } finally {
      sending = false;
      $("send").disabled = false;
      $("send").textContent = t("send");
    }
  });

  $("again").addEventListener("click", showPlay);

  applyLang();
  refreshPublic();
  setInterval(refreshPublic, 4000);
})();

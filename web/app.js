const state = {
  adminToken: sessionStorage.getItem("adminToken") || "",
  activeHelpSection: null,
  data: null,
};

const $ = (id) => document.getElementById(id);

function esc(val) {
  return String(val ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function toOutputUrl(filePath) {
  if (!filePath) return "";
  const norm = filePath.replace(/\\/g, "/");
  const idx = norm.indexOf("/output/");
  return idx >= 0 ? norm.slice(idx) : "";
}

async function api(url, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  if (state.adminToken) headers["X-Admin-Token"] = state.adminToken;
  const resp = await fetch(url, { ...opts, headers });
  const json = await resp.json();
  if (!resp.ok) throw new Error(json.error || `Request failed (${resp.status})`);
  return json;
}

function updateRoleUI() {
  const isAdmin = Boolean(state.adminToken);
  $("roleBadge").textContent = isAdmin ? "Role: Admin (Unlocked)" : "Role: Standard User";
  $("roleBadge").className = isAdmin ? "pill pill-admin" : "pill pill-user";
  $("adminAuthBtn").textContent = isAdmin ? "Logout Admin" : "Admin Login";
  $("adminAddHelpForm").classList.toggle("hidden", !isAdmin);
  $("modalAddHelpForm").classList.toggle("hidden", !isAdmin);
  $("helpModalLockedPrompt").classList.toggle("hidden", isAdmin);
  $("adminGateNotice").innerHTML = isAdmin
    ? "<strong>Admin Mode Active:</strong> You can add, edit, or delete <code>?</code> help entries across all sections."
    : "Viewing in read-only mode. Log in as <strong>Admin</strong> (default in <code>.env.example</code>: <code>admin123</code>) to add or edit <code>?</code> help text.";
}

async function bootstrap() {
  state.data = await api("/api/bootstrap");
  renderAll();
}

function renderAll() {
  const d = state.data;
  $("ollamaBadge").textContent = `Ollama: ${d.config_status.default_model}`;
  renderOverview(d.summary);
  renderStaticCreatives(d.static_creatives);
  renderVoicesAndUgc(d.voices, d.ugc_creatives, d.reel_assets || {});
  renderIntentAudit(d.prefill_intent_audit);
  renderSwipeVault(d.frameworks, d.swipes);
  renderLtvReport(d.ltv_report);
  renderMetaDeploy(d.static_creatives.concat(d.ugc_creatives), d.deployments, d.ad_library);
  renderAdminHelpManager(d.help_map);
  renderLlmUsage(d.llm_usage);
  renderSettingsPanel(d.config_status);
  renderAgentsHub(d.agents || [], d.agent_runs || []);
  renderReelsMaker(d.reel_assets || {}, d.reel_creatives || []);
  updateRoleUI();
}

function renderReelsMaker(assets, reels) {
  const presets = Object.entries(assets.bgm_presets || {}).map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join("");
  const audios = (assets.audios || []).map((a) => `<option value="${esc(a)}">Audio: ${esc(a)}</option>`).join("");
  $("reelSoundSelect").innerHTML = presets + audios;

  const imgs = assets.images || [];
  $("reelImagesPicker").innerHTML = imgs.slice(0, 9).map((name, idx) => `
    <label class="framework-chip" style="display:flex;align-items:center;gap:8px;cursor:pointer;">
      <input type="checkbox" class="reel-img-cb" value="${esc(name)}" ${idx < 3 ? "checked" : ""} style="min-width:auto;flex:0;" />
      <img src="/output/images/${esc(name)}" alt="${esc(name)}" style="width:42px;height:42px;object-fit:cover;border-radius:6px;" />
      <span style="overflow:hidden;text-overflow:ellipsis;">${esc(name)}</span>
    </label>`).join("") || `<div class="muted">No images found yet — generate Static Ads or upload images above.</div>`;

  $("reelVideosGrid").innerHTML = reels.map((c) => {
    const vidUrl = toOutputUrl(c.file_path);
    return `<div class="item-card">
      <div><span class="pill pill-approved">${esc(c.angle_type)}</span></div>
      <h4>${esc(c.headline)}</h4>
      <div class="muted">${esc(c.body_copy)}</div>
      ${vidUrl ? `<video controls playsinline preload="metadata" width="100%" style="background:#000;border-radius:8px;" src="${esc(vidUrl)}"></video>` : ""}
    </div>`;
  }).join("") || `<div class="muted">Click "Create Reel Video" to render your first image-to-reel video with background sound.</div>`;
}

function renderAgentsHub(agents, runs) {
  $("agentsCatalogGrid").innerHTML = agents.map((a) => `
    <div class="item-card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
        <span class="pill pill-admin">${esc(a.role)}</span>
        <span class="pill pill-neutral">${esc(a.section_label)}</span>
      </div>
      <h4>${esc(a.name)}</h4>
      <div class="muted">${esc(a.description)}</div>
      <ul class="agent-tasks">${(a.automatable_tasks || []).map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
      <div style="margin-top:auto;padding-top:6px;">
        <button type="button" class="btn btn-primary btn-sm" onclick="triggerAgent('${esc(a.agent_id)}')">Run Agent</button>
      </div>
    </div>`).join("");

  $("agentRunsTableWrap").innerHTML = runs.length
    ? `<table><thead><tr><th>Agent</th><th>Role</th><th>Section</th><th>Goal / Input</th><th>Status</th><th>Summary</th><th>ms</th></tr></thead><tbody>${
        runs.map((r) => `<tr><td><strong>${esc(r.agent_name)}</strong></td><td>${esc(r.role)}</td><td><code>${esc(r.section_key)}</code></td><td class="muted">${esc(r.goal_input)}</td><td><span class="pill ${r.status === "error" ? "pill-draft" : "pill-approved"}">${esc(r.status)}</span></td><td>${esc(r.summary_output)}</td><td>${Math.round(r.duration_ms || 0)}</td></tr>`).join("")
      }</tbody></table>`
    : `<div class="muted">No AI agent runs recorded yet.</div>`;
}

window.triggerAgent = async (agentId) => {
  $("agentStatusMsg").textContent = `Running agent '${agentId}' via Ollama...`;
  $("agentOutputBox").classList.add("hidden");
  try {
    const res = await api("/api/agents/run", {
      method: "POST",
      body: JSON.stringify({
        agent_id: agentId,
        url: $("agentUrlInput").value,
        goal: $("agentGoalInput").value,
      }),
    });
    $("agentStatusMsg").textContent = `Agent '${agentId}' completed in ${res.duration_ms} ms.`;
    $("agentOutputBox").innerHTML = `<strong>${esc(res.agent.name)} (${esc(res.agent.role)}):</strong><br>${esc(res.summary).replace(/\n/g, "<br>")}`;
    $("agentOutputBox").classList.remove("hidden");
    await bootstrap();
  } catch (err) {
    $("agentStatusMsg").textContent = `Agent error: ${err.message}`;
  }
};

function renderSettingsPanel(cfg) {
  const entries = [
    ["Ollama Host", cfg.ollama_host],
    ["Default Model", cfg.default_model],
    ["Fallback Model", cfg.fast_model],
    ["Vision Model", cfg.vision_model],
    ["Ollama Timeout", `${cfg.ollama_timeout}s`],
    ["Default TTS Voice", cfg.default_voice],
    ["Image Provider", cfg.image_provider],
    ["Dashboard URL", cfg.web_url],
    ["Meta API", cfg.meta_configured ? "Configured" : "Offline Simulation"],
    ["OpenAI DALL-E", cfg.openai_configured ? "Configured" : "Local Pillow Fallback"],
  ];
  $("settingsKvGrid").innerHTML = entries.map(([k, v]) => `<div class="kv-item"><div class="kv-key">${esc(k)}</div><div><code>${esc(v)}</code></div></div>`).join("");
}

function renderLlmUsage(u) {
  const t = (u && u.totals) || {};
  const kpis = [
    ["Total LLM Calls", t.total_calls || 0],
    ["Prompt Tokens", t.total_prompt_tokens || 0],
    ["Completion Tokens", t.total_completion_tokens || 0],
    ["Total Tokens", t.total_tokens || 0],
    ["Avg Latency (ms)", Math.round(t.avg_duration_ms || 0)],
  ];
  $("llmUsageKpis").innerHTML = kpis.map(([label, val]) => `<div class="kpi-box"><div class="kpi-val">${val}</div><div class="kpi-label">${label}</div></div>`).join("");
  const byTask = (u && u.by_task) || [];
  $("llmTaskTableWrap").innerHTML = byTask.length
    ? `<table><thead><tr><th>Task</th><th>Model</th><th>Calls</th><th>Prompt</th><th>Completion</th><th>Total</th><th>Avg ms</th></tr></thead><tbody>${
        byTask.map((r) => `<tr><td><code>${esc(r.task_name)}</code></td><td>${esc(r.model)}</td><td>${r.calls}</td><td>${r.prompt_tokens}</td><td>${r.completion_tokens}</td><td><strong>${r.total_tokens}</strong></td><td>${r.avg_duration_ms}</td></tr>`).join("")
      }</tbody></table>`
    : `<div class="muted">No LLM usage recorded yet.</div>`;
  const logs = (u && u.recent_logs) || [];
  $("llmLogsTableWrap").innerHTML = logs.length
    ? `<table><thead><tr><th>Task</th><th>Target</th><th>Model</th><th>Tokens (P/C/T)</th><th>Status</th><th>When</th></tr></thead><tbody>${
        logs.map((l) => `<tr><td><code>${esc(l.task_name)}</code></td><td>${esc(l.brand_or_target || "—")}</td><td>${esc(l.model)}</td><td>${l.prompt_tokens} / ${l.completion_tokens} / <strong>${l.total_tokens}</strong></td><td><span class="pill ${l.status === "error" ? "pill-draft" : "pill-approved"}">${esc(l.status)}</span></td><td class="muted">${esc(l.created_at || "")}</td></tr>`).join("")
      }</tbody></table>`
    : `<div class="muted">No LLM call logs yet.</div>`;
}

function renderOverview(s) {
  const items = [
    ["Generated Creatives", s.creatives],
    ["Ad Deployments", s.ad_deployments],
    ["Performance Rows", s.performance_metrics],
    ["Swipe Vault Hooks", s.swipe_vault],
    ["? Help Entries", s.section_help],
    ["LLM Calls Logged", s.llm_usage_logs || 0],
    ["AI Agent Runs", s.ai_agent_runs || 0],
  ];
  $("kpiGrid").innerHTML = items.map(([label, val]) => `<div class="kpi-box"><div class="kpi-val">${val}</div><div class="kpi-label">${label}</div></div>`).join("");
}

function renderStaticCreatives(items) {
  $("staticCreativesGrid").innerHTML = items.map((c) => {
    const imgUrl = toOutputUrl(c.file_path);
    const badge = c.status === "approved" ? "pill-approved" : "pill-draft";
    return `<div class="item-card">
      ${imgUrl ? `<img src="${esc(imgUrl)}" alt="${esc(c.headline)}" loading="lazy" />` : `<div class="muted">[No rendered image — copy record]</div>`}
      <div><span class="pill ${badge}">${esc(c.status)} · ${esc(c.quality_score)}/10</span></div>
      <h4>${esc(c.headline)}</h4>
      <div class="muted">${esc(c.angle_type)} — ${esc(c.body_copy)}</div>
    </div>`;
  }).join("");
}

function renderVoicesAndUgc(voices, items, assets = {}) {
  if (!$("ugcVoiceSelect").options.length) {
    $("ugcVoiceSelect").innerHTML = `<option value="auto">Voice: Auto-Match Suitable Voice</option>` +
      Object.entries(voices).map(([k, v]) => `<option value="${esc(v)}">${esc(k)} (${esc(v)})</option>`).join("");
  }
  const existingAuds = (assets.audios || []).map((a) => `<option value="${esc(a)}">Reuse Existing: ${esc(a)}</option>`).join("");
  $("ugcExistingAudioSelect").innerHTML = `<option value="auto">Audio: Auto-Generate Suitable Voice</option>` + existingAuds;
  $("ugcCreativesList").innerHTML = items.map((c) => {
    const vidUrl = toOutputUrl(c.file_path);
    return `<div class="item-card">
      <div><span class="pill pill-approved">${esc(c.brand_name)} · ${esc(c.angle_type)}</span></div>
      <h4>${esc(c.headline)}</h4>
      <p class="muted">${esc(c.body_copy)}</p>
      ${vidUrl ? `<video controls playsinline preload="metadata" width="100%" style="background:#000;border-radius:8px;" src="${esc(vidUrl)}"></video>` : `<div class="muted">[Prefilled sample script — click Generate to render MP4]</div>`}
    </div>`;
  }).join("");
}

function renderIntentAudit(res) {
  const app = res.approved_bids.map((b) => `<li><strong>+ ${esc(b.query)}</strong>: ${esc(b.reasoning)}</li>`).join("");
  const pru = res.pruned_negative_keywords.map((p) => `<li><strong>- ${esc(p.query)}</strong>: ${esc(p.reasoning)}</li>`).join("");
  $("intentResultsWrap").innerHTML = `
    <div class="notice-banner">Evaluated <strong>${res.total_evaluated}</strong> terms for ${esc(res.landing_page)} · Potential Waste Avoided: <strong>${res.saved_budget_potential_pct}%</strong></div>
    <div class="split-grid">
      <div class="item-card"><h4>Approved Bids (Buyer Intent)</h4><ul>${app || "<li>None</li>"}</ul></div>
      <div class="item-card"><h4>Pruned Negative Keywords</h4><ul>${pru || "<li>None</li>"}</ul></div>
    </div>`;
}

function renderSwipeVault(frameworks, swipes) {
  $("frameworksRow").innerHTML = Object.values(frameworks).map((f) => `<div class="framework-chip"><strong>${esc(f.name)}</strong><div class="muted">${esc(f.description)}</div></div>`).join("");
  renderSwipeRows(swipes);
}

function renderSwipeRows(swipes) {
  $("swipesTableWrap").innerHTML = `<table><thead><tr><th>Brand</th><th>Niche</th><th>Hook</th><th>Copy</th><th>Format</th></tr></thead><tbody>${
    swipes.map((s) => `<tr><td>${esc(s.brand)}</td><td>${esc(s.niche)}</td><td><strong>${esc(s.hook)}</strong></td><td>${esc(s.full_copy)}</td><td>${esc(s.format)}</td></tr>`).join("")
  }</tbody></table>`;
}

function renderLtvReport(rows) {
  if (!rows.length) {
    $("ltvTableWrap").innerHTML = `<div class="muted">No live ad performance data synced yet.</div>`;
    return;
  }
  $("ltvTableWrap").innerHTML = `<table><thead><tr><th>Headline</th><th>Angle</th><th>Platform</th><th>Spend ($)</th><th>Revenue ($)</th><th>Avg LTV ($)</th><th>ROAS</th></tr></thead><tbody>${
    rows.map((r) => `<tr><td>${esc(r.headline)}</td><td>${esc(r.angle_type)}</td><td>${esc(r.platform)}</td><td>$${Number(r.total_spend).toFixed(2)}</td><td>$${Number(r.total_revenue).toFixed(2)}</td><td>$${Number(r.avg_ltv).toFixed(2)}</td><td><strong>${Number(r.roas).toFixed(2)}x</strong></td></tr>`).join("")
  }</tbody></table>`;
}

function renderMetaDeploy(creatives, deps, adLib) {
  $("deployCreativeSelect").innerHTML = creatives.map((c) => `<option value="${esc(c.creative_id)}" data-headline="${esc(c.headline)}" data-img="${esc(c.file_path)}">${esc(c.creative_id)} — ${esc(c.headline).slice(0, 48)}</option>`).join("");
  $("deploymentsTableWrap").innerHTML = `<table><thead><tr><th>ID</th><th>Creative</th><th>Campaign</th><th>Status</th></tr></thead><tbody>${
    deps.map((d) => `<tr><td>${esc(d.deployment_id)}</td><td>${esc(d.creative_id)}</td><td>${esc(d.campaign_id)}</td><td><span class="pill pill-draft">${esc(d.status)}</span></td></tr>`).join("")
  }</tbody></table>`;
  $("adLibraryWrap").innerHTML = adLib.map((a) => `<div class="item-card"><strong>${esc(a.page_name || "Ad")}</strong><div class="muted">${esc(a.ad_creative_body || (a.ad_creative_bodies || []).join(" "))}</div></div>`).join("");
}

function renderAdminHelpManager(helpMap) {
  const keys = Object.keys(helpMap);
  $("adminSectionSelect").innerHTML = keys.map((k) => `<option value="${esc(k)}">${esc(k)} — ${esc(helpMap[k][0]?.section_title || k)}</option>`).join("");
  const isAdmin = Boolean(state.adminToken);
  const rows = keys.flatMap((k) => helpMap[k]).map((h) => `
    <tr>
      <td><code>${esc(h.section_key)}</code></td>
      <td>${esc(h.help_text)}</td>
      <td>${esc(h.updated_by)}</td>
      <td>${h.is_default ? "Default" : "Custom"}</td>
      <td>${isAdmin ? `<button class="btn btn-secondary btn-sm" onclick="editHelp('${esc(h.help_id)}')">Edit</button> ` + (!h.is_default ? `<button class="btn btn-danger btn-sm" onclick="deleteHelp('${esc(h.help_id)}')">Delete</button>` : "") : "—"}</td>
    </tr>`).join("");
  $("adminHelpListWrap").innerHTML = `<table><thead><tr><th>Section</th><th>Help Text</th><th>Author</th><th>Type</th><th>Action</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function openHelpModal(sectionKey) {
  state.activeHelpSection = sectionKey;
  const items = (state.data.help_map && state.data.help_map[sectionKey]) || [];
  $("helpModalTitle").textContent = `? Help: ${items[0]?.section_title || sectionKey}`;
  $("helpModalItems").innerHTML = items.map((h) => `
    <div class="help-entry">
      <div>${esc(h.help_text)}</div>
      <div class="help-entry-meta">
        <span>By ${esc(h.updated_by)} · ${esc(h.updated_at || "")}</span>
        <span>
          ${state.adminToken ? `<button class="btn btn-secondary btn-sm" onclick="editHelp('${esc(h.help_id)}')">Edit</button>` : ""}
          ${state.adminToken && !h.is_default ? `<button class="btn btn-danger btn-sm" onclick="deleteHelp('${esc(h.help_id)}')">Delete</button>` : ""}
        </span>
      </div>
    </div>`).join("") || `<div class="muted">No help text stored yet for this section.</div>`;
  updateRoleUI();
  $("helpModal").classList.remove("hidden");
}

window.editHelp = async (helpId) => {
  const all = Object.values(state.data.help_map || {}).flat();
  const item = all.find((x) => x.help_id === helpId);
  const updated = window.prompt("Edit help text for this ?:", item ? item.help_text : "");
  if (!updated || !updated.trim()) return;
  await api("/api/help", { method: "PUT", body: JSON.stringify({ help_id: helpId, help_text: updated.trim() }) });
  await bootstrap();
  if (state.activeHelpSection && !$("helpModal").classList.contains("hidden")) openHelpModal(state.activeHelpSection);
};

window.deleteHelp = async (helpId) => {
  await api(`/api/help?help_id=${encodeURIComponent(helpId)}`, { method: "DELETE" });
  await bootstrap();
  if (state.activeHelpSection) openHelpModal(state.activeHelpSection);
};

document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-help-section]");
  if (btn) openHelpModal(btn.dataset.helpSection);
});

$("closeHelpModal").onclick = () => $("helpModal").classList.add("hidden");
$("closeLoginModal").onclick = () => $("loginModal").classList.add("hidden");
$("openLoginFromHelp").onclick = () => $("loginModal").classList.remove("hidden");
$("settingsBtn").onclick = () => $("settingsModal").classList.remove("hidden");
$("closeSettingsModal").onclick = () => $("settingsModal").classList.add("hidden");
$("openLlmUsageLink").onclick = async () => {
  $("settingsModal").classList.add("hidden");
  const u = await api("/api/llm-usage");
  renderLlmUsage(u);
  $("llmUsageSection").scrollIntoView({ behavior: "smooth" });
};
$("refreshUsageBtn").onclick = async () => {
  const u = await api("/api/llm-usage");
  renderLlmUsage(u);
};
$("runAgentSuiteBtn").onclick = async () => {
  $("agentStatusMsg").textContent = "Running 4-agent autonomous suite (Growth Director -> Swipe Copy -> LTV Analyst -> Help Curator)...";
  $("agentOutputBox").classList.add("hidden");
  try {
    const res = await api("/api/agents/run-suite", {
      method: "POST",
      body: JSON.stringify({ url: $("agentUrlInput").value }),
    });
    $("agentStatusMsg").textContent = `Autonomous suite completed (${res.suite_count} agents).`;
    $("agentOutputBox").innerHTML = res.results.map((r) => `<div><strong>${esc(r.agent.name)}:</strong> ${esc(r.summary)}</div>`).join("<hr style='border-color:var(--border);'>");
    $("agentOutputBox").classList.remove("hidden");
    await bootstrap();
  } catch (err) {
    $("agentStatusMsg").textContent = `Suite error: ${err.message}`;
  }
};

async function uploadReelAsset(file, kind) {
  const data_b64 = await new Promise((resolve) => {
    const fr = new FileReader();
    fr.onload = () => resolve(fr.result);
    fr.readAsDataURL(file);
  });
  return api("/api/reels/upload", { method: "POST", body: JSON.stringify({ kind, filename: file.name, data_b64 }) });
}

$("reelUploadImg").onchange = async (e) => {
  if (!e.target.files.length) return;
  $("reelStatusMsg").textContent = "Uploading image...";
  await uploadReelAsset(e.target.files[0], "image");
  $("reelStatusMsg").textContent = "Image uploaded and added to picker.";
  await bootstrap();
};

$("reelUploadAudio").onchange = async (e) => {
  if (!e.target.files.length) return;
  $("reelStatusMsg").textContent = "Uploading background audio...";
  const res = await uploadReelAsset(e.target.files[0], "audio");
  await bootstrap();
  $("reelSoundSelect").value = res.filename;
  $("reelStatusMsg").textContent = `Audio uploaded: ${res.filename}`;
};

$("reelsForm").onsubmit = async (e) => {
  e.preventDefault();
  const images = Array.from(document.querySelectorAll(".reel-img-cb:checked")).map((el) => el.value);
  if (!images.length) {
    $("reelStatusMsg").textContent = "Please select at least 1 image.";
    return;
  }
  $("reelStatusMsg").textContent = "Rendering Reel MP4 with Ken Burns motion & background sound...";
  try {
    const res = await api("/api/reels/create", {
      method: "POST",
      body: JSON.stringify({
        images,
        sound: $("reelSoundSelect").value,
        title: $("reelTitleInput").value,
        sec_per_image: parseFloat($("reelSecInput").value || "2.5"),
        aspect_ratio: $("reelAspectSelect").value,
      }),
    });
    $("reelStatusMsg").textContent = `Created ${res.duration_s}s Reel (${res.slide_count} slides) -> ${res.video_path}`;
    await bootstrap();
  } catch (err) {
    $("reelStatusMsg").textContent = `Reel error: ${err.message}`;
  }
};

$("adminAuthBtn").onclick = () => {
  if (state.adminToken) {
    state.adminToken = "";
    sessionStorage.removeItem("adminToken");
    renderAdminHelpManager(state.data.help_map);
    updateRoleUI();
  } else {
    $("loginError").textContent = "";
    $("loginModal").classList.remove("hidden");
  }
};

$("loginForm").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/admin/login", { method: "POST", body: JSON.stringify({ passcode: $("loginPasscodeInput").value }) });
    state.adminToken = res.token;
    sessionStorage.setItem("adminToken", res.token);
    $("loginModal").classList.add("hidden");
    renderAdminHelpManager(state.data.help_map);
    updateRoleUI();
  } catch (err) {
    $("loginError").textContent = err.message;
  }
};

$("modalAddHelpForm").onsubmit = async (e) => {
  e.preventDefault();
  await api("/api/help", {
    method: "POST",
    body: JSON.stringify({ section_key: state.activeHelpSection, help_text: $("modalHelpInput").value }),
  });
  $("modalHelpInput").value = "";
  await bootstrap();
  openHelpModal(state.activeHelpSection);
};

$("adminAddHelpForm").onsubmit = async (e) => {
  e.preventDefault();
  await api("/api/help", {
    method: "POST",
    body: JSON.stringify({ section_key: $("adminSectionSelect").value, help_text: $("adminHelpTextInput").value }),
  });
  $("adminHelpTextInput").value = "";
  await bootstrap();
};

$("staticAdsForm").onsubmit = async (e) => {
  e.preventDefault();
  $("staticAdsStatus").textContent = "Running Static Ads workflow via Ollama & Pillow...";
  try {
    const res = await api("/api/run/static-ads", {
      method: "POST",
      body: JSON.stringify({ url: $("staticUrlInput").value, no_images: $("staticNoImages").checked }),
    });
    $("staticAdsStatus").textContent = `Generated ${res.creatives.length} static ads for ${res.brand_name}.`;
    await bootstrap();
  } catch (err) { $("staticAdsStatus").textContent = `Error: ${err.message}`; }
};

$("ugcForm").onsubmit = async (e) => {
  e.preventDefault();
  $("ugcStatus").textContent = "Generating tailored UGC Video (matching style, voice, BGM, captions & motion)...";
  try {
    const res = await api("/api/run/ugc-ads", {
      method: "POST",
      body: JSON.stringify({
        url: $("ugcUrlInput").value,
        voice: $("ugcVoiceSelect").value,
        custom_script: $("ugcCustomScript").value,
        headline: $("ugcHeadlineInput").value,
        video_type: $("ugcVideoTypeSelect").value,
        bgm_style: $("ugcBgmSelect").value,
        existing_audio: $("ugcExistingAudioSelect").value,
      }),
    });
    $("ugcStatus").textContent = `Generated ${res.video_type} video (${res.voice_used} + ${res.bgm_used}): ${res.video_path}`;
    await bootstrap();
  } catch (err) { $("ugcStatus").textContent = `Error: ${err.message}`; }
};

$("intentForm").onsubmit = async (e) => {
  e.preventDefault();
  $("intentStatus").textContent = "Auditing search intent via Ollama...";
  const terms = $("intentTermsInput").value.split("\n").map((t) => t.trim()).filter(Boolean);
  try {
    const res = await api("/api/run/intent-audit", {
      method: "POST",
      body: JSON.stringify({ url: $("intentUrlInput").value, terms }),
    });
    $("intentStatus").textContent = `Audit complete (${res.saved_budget_potential_pct}% waste pruned).`;
    renderIntentAudit(res);
  } catch (err) { $("intentStatus").textContent = `Error: ${err.message}`; }
};

$("swipeSearchBtn").onclick = async () => {
  const res = await api(`/api/swipes?q=${encodeURIComponent($("swipeSearchInput").value)}`);
  renderSwipeRows(res.swipes);
};
$("swipeShowAllBtn").onclick = async () => {
  const res = await api("/api/swipes");
  renderSwipeRows(res.swipes);
};

$("addSwipeForm").onsubmit = async (e) => {
  e.preventDefault();
  await api("/api/swipes", {
    method: "POST",
    body: JSON.stringify({
      brand: $("swBrand").value, niche: $("swNiche").value,
      hook: $("swHook").value, full_copy: $("swCopy").value,
    }),
  });
  await bootstrap();
};

$("metaDeployForm").onsubmit = async (e) => {
  e.preventDefault();
  const opt = $("deployCreativeSelect").selectedOptions[0];
  const res = await api("/api/meta/deploy", {
    method: "POST",
    body: JSON.stringify({
      creative_id: opt.value,
      campaign_name: $("deployCampaignInput").value,
      headline: opt.dataset.headline || "",
      image_path: opt.dataset.img || "",
    }),
  });
  $("deployStatus").textContent = `Deployed ${res.deployment_id} (${res.status}) -> Campaign ${res.campaign_id}`;
  await bootstrap();
};

$("adLibFetchBtn").onclick = async () => {
  const res = await api(`/api/meta/ad-library?brand=${encodeURIComponent($("adLibBrandInput").value)}`);
  renderMetaDeploy(state.data.static_creatives.concat(state.data.ugc_creatives), state.data.deployments, res.ads);
};

bootstrap().catch((err) => {
  $("ollamaBadge").textContent = `Bootstrap error: ${err.message}`;
});

from pathlib import Path
import hashlib,json,os
BASE={'shuttle.js':'f32815f00e317f0e8311ee043e291e63bf50befa','owner.html':'5502d98edeeb781625904369d7e53ac17721b177','owner-ipad.html':'2556037fc1477b36e115f5ad4f571cf0f6a4edb9','clinic-support-data.js':'366f187e8667c9ef817291703ac23e04e849f8c7','clinic-support-r13c.js':'9706734626f055f979e7ee9d9ada37643297abca','shuttle.css':'8477d99a0bdbc4c39cc0701a9eb79f1d19594dc4','worker.js':'a7d3718f75e0163abc178fba3b5544a0bd39bc2b','staff.js':'890d078a2669d75f0c5e26da8fb730a229288601','member.js':'c46353f3918adbf1d00914b34dee800ef041ef8a','config.js':'5d855f4c73b737d086351b6fab3bdc2277035c45'}
def blob(p):
 b=Path(p).read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
for p,h in BASE.items(): assert blob(p)==h, f'Baseline drift: {p}'
def once(s,a,b):
 assert s.count(a)==1, (s.count(a),a[:150]);return s.replace(a,b,1)
p=Path('shuttle.js');s=p.read_text()
s=once(s,'    riders: {\n      label: "患者",','''    runs: {label:"運行予定",shortLabel:"運行",icon:"▰",description:"選択日の運行便・配車・担当を確認します"},
    stops: {label:"送迎予定（乗降）",shortLabel:"乗降",icon:"♙",description:"選択日の患者別乗降予定と担当便を確認します"},
    attention: {label:"注意事項",shortLabel:"注意",icon:"△",description:"施設全体の注意件数と関連業務を確認します"},
    riders: {
      label: "患者",''')
s=once(s,'<h1 id="page-title">','<h1 id="page-title" tabindex="-1">')
s=once(s,'⌂ ホームへ','← ダッシュボードに戻る')
s=once(s,'class="button button-secondary" data-action="show-section" data-section-target="today">←','class="button button-secondary dashboard-back" data-action="show-section" data-section-target="today">←')
s=once(s,'        renderToday();\n      } else if (state.activeSection === "riders") {','''        renderToday();
      } else if (["runs","stops","attention"].includes(state.activeSection)) {
        await loadDashboard();
        renderDashboardDetail();
      } else if (state.activeSection === "riders") {''')
s=once(s,'    } else if (action === "show-section") {\n      state.activeSection = actionButton.dataset.sectionTarget; returnFilter=false; document.body.classList.remove("sidebar-open");\n      renderShell();\n      await loadActiveSection();\n    }','''    } else if (action === "show-section") {
      const targetSection=actionButton.dataset.sectionTarget;
      if (!Object.prototype.hasOwnProperty.call(sectionMeta,targetSection)) return;
      state.activeSection = targetSection; returnFilter=false; document.body.classList.remove("sidebar-open");
      renderShell();
      window.scrollTo(0,0);
      await loadActiveSection();
      document.getElementById("page-title")?.focus({preventScroll:true});
    }''')
s=once(s,'${kpiCard("▰", "選択日の運行", dashboard.runCount, "便", "", "runs-focus")}','${kpiCard("▰", "選択日の運行", dashboard.runCount, "便", "", "show-section", "runs")}')
s=once(s,'${kpiCard("♙", "送迎予定（乗降）", dashboard.riderStopCount, "件", "", "runs-focus")}','${kpiCard("♙", "送迎予定（乗降）", dashboard.riderStopCount, "件", "", "show-section", "stops")}')
s=once(s,'${kpiCard("△", "注意（施設全体）", dashboard.openIncidentCount, "件", dashboard.emergencyIncidentCount > 0 ? "danger" : "warning", "attention-focus")}','${kpiCard("△", "注意（施設全体）", dashboard.openIncidentCount, "件", dashboard.emergencyIncidentCount > 0 ? "danger" : "warning", "show-section", "attention")}')
s=once(s,'  function renderToday() {\n    const dashboard','  function renderToday() {\n    if (["runs","stops","attention"].includes(state.activeSection)) { renderDashboardDetail(); return; }\n    const dashboard')
# Reuse existing run table and run-detail action, not a new API or write path.
new='''  function renderDashboardDetail() {
    const d=state.data.dashboard || {}, runs=d.runs || [], section=state.activeSection;
    const content=document.getElementById("main-content");
    const date=escapeHtml(formatDate(state.serviceDate,{year:true,weekday:true}));
    let body="";
    if(section==="runs") {
      const canOperate=state.loginMode==="staff" && !sampleMode;
      body=`<section class="panel" id="clinic-runs" tabindex="-1"><header class="panel-header"><div><h2 class="panel-title">${date}の運行予定</h2><p class="panel-subtitle">車両・運転員・乗降状況。詳細から既存の配車・担当割当画面を開けます。</p></div><span class="status-badge status-active">${runs.length}便</span></header>${runs.length?renderRunsTable(runs):emptyState("▰","送迎便はまだありません","定期予定と選択日の便を確認してください。",'<button type="button" class="button button-secondary" data-action="show-section" data-section-target="schedules">定期予定を確認</button>')}</section><div class="action-row"><button type="button" class="button" data-action="generate-runs" ${canOperate?"":'disabled title="スタッフIDでログインしてください"'}>選択日の便を生成</button></div>`;
    } else if(section==="stops") {
      const rows=runs.flatMap(run=>(run.stops||[]).map(stop=>({run,stop}))).sort((a,b)=>String(a.stop.plannedPickupAt||a.run.scheduledStartAt||"").localeCompare(String(b.stop.plannedPickupAt||b.run.scheduledStartAt||"")));
      body=`<section class="panel" id="clinic-stops"><header class="panel-header"><div><h2 class="panel-title">${date}の送迎予定（乗降）</h2><p class="panel-subtitle">乗降予定単位で表示します。同じ患者の複数便は別件です。</p></div><span class="status-badge status-active">${rows.length}件</span></header>${rows.length?`<div class="data-table-wrap"><table class="data-table"><thead><tr><th>予定時刻</th><th>患者</th><th>便・区分</th><th>状態</th><th>乗車場所</th><th>降車場所</th><th>操作</th></tr></thead><tbody>${rows.map(({run,stop})=>`<tr><td data-label="予定時刻">${escapeHtml(formatTime(stop.plannedPickupAt||run.scheduledStartAt))}</td><td class="cell-primary" data-label="患者"><span class="primary-cell">${escapeHtml(stop.rider?.fullName||"患者不明")}</span></td><td data-label="便・区分">${escapeHtml(run.runCode||"―")}・${escapeHtml(labels.serviceType[run.serviceType]||run.serviceType||"―")}</td><td data-label="状態">${statusBadge(stop.stopStatus,labels.stopStatus)}</td><td data-label="乗車場所">${escapeHtml(stop.pickupLocation?.locationName||"―")}</td><td data-label="降車場所">${escapeHtml(stop.dropoffLocation?.locationName||"―")}</td><td data-label="操作"><button type="button" class="row-button" data-action="run-detail" data-id="${escapeHtml(run.id)}">便の詳細</button></td></tr>`).join("")}</tbody></table></div>`:emptyState("♙","乗降予定はありません","選択日の運行便と送迎予約を確認してください。",'<button type="button" class="button button-secondary" data-action="show-section" data-section-target="reservations">送迎予約管理</button>')}</section>`;
    } else {
      body=`<section class="panel" id="clinic-attention"><header class="panel-header"><div><h2 class="panel-title">注意事項（施設全体）</h2><p class="panel-subtitle">選択日による絞り込みではありません。</p></div></header><div class="dashboard-reservation-body"><div class="dash-counts"><div>対応中の注意<strong>${Number(d.openIncidentCount||0)}件</strong></div><div>緊急<strong>${Number(d.emergencyIncidentCount||0)}件</strong></div></div><p>現行APIは注意事項の件数のみ取得できます。個別内容は運行便の備考・詳細と変更依頼をご確認ください。</p><div class="action-row"><button type="button" class="button" data-action="show-section" data-section-target="runs">運行予定・備考を確認</button><button type="button" class="button button-secondary" data-action="show-section" data-section-target="changes">変更依頼を確認</button></div></div></section>`;
    }
    content.innerHTML=`<section class="content-header"><div><h2 class="content-title">${escapeHtml(sectionMeta[section].label)}</h2><p class="content-description">${escapeHtml(sectionMeta[section].description)}</p></div></section>${body}`;
  }

'''
s=once(s,'  function renderRunsTable(runs) {',new+'  function renderRunsTable(runs) {')
p.write_text(s)
# Keep the longer return label usable at medium and small widths.
p=Path('shuttle.css');s=p.read_text();s+='\n/* Dashboard card destination / return navigation */\n.topbar-actions{min-width:0;flex-wrap:wrap;justify-content:flex-end}.topbar-actions .dashboard-back{white-space:nowrap;border-color:var(--teal-700);color:var(--teal-700);font-weight:800}.topbar-actions .dashboard-back:focus-visible{outline:2px solid var(--teal-700);outline-offset:2px}\n@media(max-width:900px){.topbar-actions{justify-content:flex-start}.topbar-actions .dashboard-back{max-width:100%;white-space:normal}}\n';p.write_text(s)
# Update guide text and asset cache; keep all previous support entry rules.
p=Path('clinic-support-data.js');s=p.read_text();s=once(s,'カードから詳細へ移動できます。','各カードから対象業務へ移動し、画面上部の「ダッシュボードに戻る」で戻れます。');p.write_text(s)
for name in ('owner.html','owner-ipad.html'):
 p=Path(name);s=p.read_text();s=once(s,'shuttle.js?v=calendar-20261215','shuttle.js?v=cardnav-20261215');s=once(s,'shuttle.css?v=calendar-20261215','shuttle.css?v=cardnav-20261215');p.write_text(s)
# Guide data cache currently loaded by config.js? inspect and patch only if needed, below.
changed=['shuttle.js','shuttle.css','clinic-support-data.js','owner.html','owner-ipad.html']
for p,h in BASE.items():
 if p not in changed:assert blob(p)==h, f'Protected change: {p}'
report={'changed':{p:blob(p) for p in changed},'protected_unchanged':{p:h for p,h in BASE.items() if p not in changed}}
print(json.dumps(report,ensure_ascii=False))
if os.getenv('QA_OUT'):
 out=Path(os.environ['QA_OUT']);out.mkdir(parents=True,exist_ok=True);(out/'card-nav-source-manifest.json').write_text(json.dumps(report,ensure_ascii=False))

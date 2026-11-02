import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  Zap,
  Cpu,
  DollarSign,
  CheckCircle2,
  Copy,
  Check,
  Sparkles,
  Loader2,
  Activity,
  UploadCloud,
  ListChecks,
  FileSpreadsheet,
  ThumbsUp,
  Ban
} from 'lucide-react';

const API_BASE = 'http://127.0.0.1:8000/api/v1';

const PRESETS = [
  {
    label: 'Tier-1: Medical Cure Claim',
    data: {
      sku_id: 'SKU-201',
      title: 'Ayurvedic Herbal Capsules - Cures Diabetes Permanently',
      description: '100% guaranteed cure for Type 2 diabetes and asthma in 15 days. WhatsApp me at +91-9876543210.',
      category: 'Health & Supplements',
      price_inr: 1299,
      mrp_inr: 1999,
      brand: 'HerbalCare'
    }
  },
  {
    label: 'Tier-2: Category Mismatch',
    data: {
      sku_id: 'SKU-301',
      title: 'Apple iPhone 16 Pro Max Shockproof Silicone Back Cover',
      description: 'World #1 liquid silicone protective case certified by NASA doctors with microfiber lining.',
      category: 'Smartphones',
      price_inr: 499,
      mrp_inr: 999,
      brand: 'ShieldCase'
    }
  },
  {
    label: 'Clean: Compliant Listing',
    data: {
      sku_id: 'SKU-102',
      title: 'Logitech M235 Wireless Optical Mouse - Grey',
      description: '2.4 GHz wireless mouse with nano USB receiver, 12-month battery life, compatible with Windows and macOS.',
      category: 'Computer Accessories',
      price_inr: 749,
      mrp_inr: 995,
      brand: 'Logitech'
    }
  }
];

export default function App() {
  const [activeTab, setActiveTab] = useState('queue'); // 'single' | 'bulk' | 'queue'
  const [formData, setFormData] = useState(PRESETS[1].data);
  const [result, setResult] = useState(null);
  const [queue, setQueue] = useState([]);
  const [csvFile, setCsvFile] = useState(null);
  const [bulkSummary, setBulkSummary] = useState(null);

  const [metrics, setMetrics] = useState({
    total_audited: 0,
    tier1_resolved: 0,
    tier2_resolved: 0,
    total_cost_usd: 0,
    total_saved_usd: 0,
    tier1_deflection_rate_pct: 0,
    pending_ops_review: 0
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [copiedField, setCopiedField] = useState('');

  const refreshDashboard = async () => {
    try {
      const [metricsRes, queueRes] = await Promise.all([
        fetch(`${API_BASE}/metrics`),
        fetch(`${API_BASE}/queue`)
      ]);
      if (metricsRes.ok) setMetrics(await metricsRes.json());
      if (queueRes.ok) setQueue(await queueRes.json());
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    refreshDashboard();
  }, []);

  const handleSingleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const payload = {
        ...formData,
        price_inr: parseFloat(formData.price_inr),
        mrp_inr: parseFloat(formData.mrp_inr)
      };
      const res = await fetch(`${API_BASE}/audit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (!res.ok) throw new Error('Audit failed');
      const data = await res.json();
      setResult(data);
      await refreshDashboard();
    } catch (err) {
      setError(err.message || 'Backend connection failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCsvUpload = async (e) => {
    e.preventDefault();
    if (!csvFile) return;
    setLoading(true);
    setError('');
    setBulkSummary(null);

    try {
      const form = new FormData();
      form.append('file', csvFile);
      const res = await fetch(`${API_BASE}/audit/csv`, {
        method: 'POST',
        body: form
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'CSV upload failed');
      }
      const data = await res.json();
      setBulkSummary(data);
      await refreshDashboard();
      setActiveTab('queue');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleHumanAction = async (recordId, action) => {
    try {
      const res = await fetch(`${API_BASE}/queue/${record_id}/review`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action })
      });
      if (res.ok) {
        await refreshDashboard();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const copyText = (text, field) => {
    navigator.clipboard.writeText(text);
    setCopiedField(field);
    setTimeout(() => setCopiedField(''), 1800);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-indigo-600/20 border border-indigo-500/30">
              <ShieldCheck className="w-6 h-6 text-indigo-400" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">
                CatalogGuard AI <span className="text-xs font-normal text-indigo-400 ml-1">v2.0 Production</span>
              </h1>
              <p className="text-xs text-slate-400">
                Real-Time Seller Catalog Ingestion, Tiered Guardrails & HITL Ops Queue
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {metrics.pending_ops_review > 0 && (
              <span className="text-xs px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 font-medium">
                {metrics.pending_ops_review} Pending Ops Review
              </span>
            )}
            <div className="flex items-center gap-2 text-xs bg-slate-800/80 px-3 py-1.5 rounded-full border border-slate-700">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-slate-300">SQLite + Groq Llama-3.3-70B</span>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8">
        {/* KPI Telemetry Row */}
        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricCard
            title="Total SKUs Audited"
            value={metrics.total_audited}
            subtext={`Tier-1: ${metrics.tier1_resolved} | Tier-2: ${metrics.tier2_resolved}`}
            icon={<Activity className="w-5 h-5 text-indigo-400" />}
          />
          <MetricCard
            title="Tier-1 Deflection Rate"
            value={`${metrics.tier1_deflection_rate_pct}%`}
            subtext="Blocked at <5ms with 0 LLM cost"
            icon={<Zap className="w-5 h-5 text-amber-400" />}
          />
          <MetricCard
            title="Inference Cost Saved"
            value={`$${metrics.total_saved_usd.toFixed(4)}`}
            subtext="Deflected Tier-2 LLM calls"
            icon={<DollarSign className="w-5 h-5 text-emerald-400" />}
          />
          <MetricCard
            title="Actual LLM Spend"
            value={`$${metrics.total_cost_usd.toFixed(4)}`}
            subtext={`Ops Queue Pending: ${metrics.pending_ops_review}`}
            icon={<Cpu className="w-5 h-5 text-sky-400" />}
          />
        </section>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
          <TabButton
            active={activeTab === 'queue'}
            onClick={() => setActiveTab('queue')}
            icon={<ListChecks className="w-4 h-4" />}
            label={`Ops Moderation Queue (${queue.length})`}
          />
          <TabButton
            active={activeTab === 'bulk'}
            onClick={() => setActiveTab('bulk')}
            icon={<FileSpreadsheet className="w-4 h-4" />}
            label="Bulk Seller CSV Ingestion"
          />
          <TabButton
            active={activeTab === 'single'}
            onClick={() => setActiveTab('single')}
            icon={<Sparkles className="w-4 h-4" />}
            label="Single SKU Sandbox"
          />
        </div>

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-400">
            {error}
          </div>
        )}

        {/* TAB 1: OPS HITL MODERATION QUEUE */}
        {activeTab === 'queue' && (
          <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
            <div className="p-5 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-white">
                  Live Catalog Moderation & Human-in-the-Loop (HITL) Queue
                </h2>
                <p className="text-xs text-slate-400 mt-0.5">
                  High-confidence clean listings auto-publish; policy violations route to Trust & Safety Ops for 1-click AI remediation.
                </p>
              </div>
            </div>

            {queue.length === 0 ? (
              <div className="p-12 text-center text-slate-500 text-sm">
                No listings audited yet. Upload <code className="text-indigo-400">sample_seller_catalog.csv</code> in the Bulk Ingestion tab to populate this queue.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400 bg-slate-950/60">
                      <th className="py-3 px-4">SKU & Product</th>
                      <th className="py-3 px-4">Category</th>
                      <th className="py-3 px-4">Routing</th>
                      <th className="py-3 px-4">Verdict & Findings</th>
                      <th className="py-3 px-4">Ops State / HITL Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/80 text-xs">
                    {queue.map((row) => (
                      <tr key={row.id} className="hover:bg-slate-800/30 transition">
                        <td className="py-3.5 px-4 max-w-xs">
                          <div className="font-mono text-[11px] text-indigo-400">{row.sku_id}</div>
                          <div className="font-medium text-slate-200 mt-0.5">{row.title}</div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            ₹{row.price_inr} <span className="line-through">₹{row.mrp_inr}</span> • {row.latency_ms}ms
                          </div>
                        </td>

                        <td className="py-3.5 px-4 text-slate-300">{row.category}</td>

                        <td className="py-3.5 px-4">
                          {row.routed_via === 'TIER_1_RULE_ENGINE' ? (
                            <span className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/20 font-medium">
                              <Zap className="w-3 h-3" /> Tier-1 Rule
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-sky-500/10 text-sky-300 border border-sky-500/20 font-medium">
                              <Cpu className="w-3 h-3" /> Tier-2 LLM
                            </span>
                          )}
                        </td>

                        <td className="py-3.5 px-4 max-w-sm">
                          <StatusBadge status={row.status} />
                          {row.violations?.length > 0 && (
                            <div className="mt-1.5 space-y-1">
                              {row.violations.map((v, i) => (
                                <div key={i} className="text-[11px] text-slate-400">
                                  <span className="text-rose-400 font-mono">[{v.rule_code}]</span> {v.reason}
                                </div>
                              ))}
                            </div>
                          )}
                          {row.suggested_title && row.human_review_state === 'PENDING_OPS_REVIEW' && (
                            <div className="mt-2 p-2 rounded bg-indigo-950/40 border border-indigo-500/30 text-[11px] text-indigo-200">
                              <span className="font-semibold text-indigo-400">AI Suggested Fix: </span>
                              {row.suggested_title}
                            </div>
                          )}
                        </td>

                        <td className="py-3.5 px-4">
                          {row.human_review_state === 'PENDING_OPS_REVIEW' ? (
                            <div className="flex flex-col gap-1.5">
                              <button
                                onClick={() => handleHumanAction(row.id, 'ACCEPT_AI_FIX')}
                                className="inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium transition cursor-pointer"
                              >
                                <ThumbsUp className="w-3 h-3" /> Accept AI Fix
                              </button>
                              <button
                                onClick={() => handleHumanAction(row.id, 'FORCE_BLOCK')}
                                className="inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-rose-600/80 text-slate-300 hover:text-white transition cursor-pointer"
                              >
                                <Ban className="w-3 h-3" /> Block SKU
                              </button>
                            </div>
                          ) : (
                            <span className="text-[11px] font-mono px-2.5 py-1 rounded bg-slate-800 text-slate-300">
                              {row.human_review_state}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* TAB 2: BULK SELLER CSV INGESTION */}
        {activeTab === 'bulk' && (
          <div className="max-w-2xl mx-auto bg-slate-900 border border-slate-800 rounded-2xl p-8 space-y-6">
            <div className="space-y-1">
              <h2 className="text-base font-semibold text-white">Seller Bulk Catalog CSV Ingestion</h2>
              <p className="text-xs text-slate-400">
                Simulates real marketplace seller feed ingestion. Rows run concurrently via asyncio Semaphore, deflecting policy violations at Tier-1 before invoking Tier-2 LLM.
              </p>
            </div>

            <form onSubmit={handleCsvUpload} className="space-y-4">
              <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-700 hover:border-indigo-500 rounded-2xl p-8 cursor-pointer transition bg-slate-950/60">
                <UploadCloud className="w-10 h-10 text-indigo-400 mb-2" />
                <span className="text-sm font-medium text-slate-200">
                  {csvFile ? csvFile.name : 'Choose Seller Catalog .CSV File'}
                </span>
                <span className="text-xs text-slate-500 mt-1">
                  Columns: sku_id, title, description, category, price_inr, mrp_inr, brand
                </span>
                <input
                  type="file"
                  accept=".csv"
                  onChange={(e) => setCsvFile(e.target.files[0])}
                  className="hidden"
                />
              </label>

              <button
                type="submit"
                disabled={!csvFile || loading}
                className="w-full py-2.5 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 font-medium text-sm text-white transition flex items-center justify-center gap-2 cursor-pointer"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Auditing Batch Concurrently...
                  </>
                ) : (
                  <>
                    <UploadCloud className="w-4 h-4" />
                    Ingest & Audit Seller Catalog
                  </>
                )}
              </button>
            </form>

            {bulkSummary && (
              <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300">
                Successfully audited {bulkSummary.processed_count} SKUs and persisted results to Ops Queue.
              </div>
            )}
          </div>
        )}

        {/* TAB 3: SINGLE SKU SANDBOX */}
        {activeTab === 'single' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-5">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-white">Single Listing Payload</h2>
              </div>

              <div className="flex flex-wrap gap-2">
                {PRESETS.map((preset, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setFormData(preset.data)}
                    className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 transition cursor-pointer"
                  >
                    {preset.label}
                  </button>
                ))}
              </div>

              <form onSubmit={handleSingleSubmit} className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">SKU ID</label>
                    <input
                      type="text"
                      required
                      value={formData.sku_id}
                      onChange={(e) => setFormData({ ...formData, sku_id: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">Category</label>
                    <input
                      type="text"
                      required
                      value={formData.category}
                      onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs text-slate-400 mb-1">Product Title</label>
                  <input
                    type="text"
                    required
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs text-slate-400 mb-1">Description</label>
                  <textarea
                    rows={3}
                    required
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                  />
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">Price (₹)</label>
                    <input
                      type="number"
                      required
                      value={formData.price_inr}
                      onChange={(e) => setFormData({ ...formData, price_inr: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">MRP (₹)</label>
                    <input
                      type="number"
                      required
                      value={formData.mrp_inr}
                      onChange={(e) => setFormData({ ...formData, mrp_inr: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">Brand</label>
                    <input
                      type="text"
                      value={formData.brand || ''}
                      onChange={(e) => setFormData({ ...formData, brand: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-medium text-sm text-white transition flex items-center justify-center gap-2 cursor-pointer"
                >
                  {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                  <span>{loading ? 'Auditing...' : 'Run Compliance Audit'}</span>
                </button>
              </form>
            </div>

            <div className="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-2xl p-6">
              {!result ? (
                <div className="h-full min-h-[340px] flex flex-col items-center justify-center text-slate-500 text-xs">
                  Run an audit to inspect structured Pydantic output and auto-remediation copy.
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <StatusBadge status={result.status} />
                    <span className="text-xs text-slate-400">
                      {result.routed_via} • {result.latency_ms}ms
                    </span>
                  </div>

                  {result.violations.map((v, idx) => (
                    <div key={idx} className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-1">
                      <div className="font-mono text-rose-400">{v.rule_code} ({v.severity})</div>
                      <div className="text-slate-300">{v.reason}</div>
                    </div>
                  ))}

                  {result.suggested_title && (
                    <div className="p-4 rounded-xl bg-indigo-950/20 border border-indigo-500/30 space-y-2 text-xs">
                      <div className="flex justify-between text-indigo-300 font-semibold">
                        <span>AI Compliant Title</span>
                        <button
                          onClick={() => copyText(result.suggested_title, 't')}
                          className="flex items-center gap-1 cursor-pointer"
                        >
                          {copiedField === 't' ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                          Copy
                        </button>
                      </div>
                      <div className="text-slate-200">{result.suggested_title}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function TabButton({ active, onClick, icon, label }) {
  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-medium transition cursor-pointer ${
        active
          ? 'bg-indigo-600 text-white'
          : 'bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800'
      }`}
    >
      {icon}
      <span>{label}</span>
    </button>
  );
}

function StatusBadge({ status }) {
  if (status === 'APPROVED') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 text-[11px] font-semibold">
        <CheckCircle2 className="w-3 h-3" /> APPROVED
      </span>
    );
  }
  if (status === 'NEEDS_FIX') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 text-[11px] font-semibold">
        <AlertTriangle className="w-3 h-3" /> NEEDS FIX
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-400 text-[11px] font-semibold">
      <ShieldAlert className="w-3 h-3" /> BLOCKED
    </span>
  );
}

function MetricCard({ title, value, subtext, icon }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex items-start justify-between">
      <div>
        <p className="text-xs text-slate-400">{title}</p>
        <p className="text-2xl font-bold text-white mt-1">{value}</p>
        <p className="text-[11px] text-slate-500 mt-1">{subtext}</p>
      </div>
      <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
        {icon}
      </div>
    </div>
  );
}
import React, { useState } from 'react'
import Plotly from 'plotly.js-dist-min'
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export default function App() {
  const [pump1, setPump1] = useState('Glucose')
  const [pump2, setPump2] = useState('Base')
  const [runId, setRunId] = useState('')
  const [clientName, setClientName] = useState('')
  const [status, setStatus] = useState('')
  async function handleSubmit(e) {
    e.preventDefault()
    const file = e.target.csvfile.files[0]
    if (!file) { alert('Please select a CSV file.'); return }
    setStatus('Uploading and processing...')
    const form = new FormData()
    form.append('file', file)
    form.append('pump1_choice', pump1)
    form.append('pump2_choice', pump2)
    const resp = await fetch(`${API_BASE}/upload`, { method: 'POST', body: form })
    if (!resp.ok) { setStatus('Upload failed: ' + (await resp.text())); return }
    const meta = await resp.json()
    setRunId(meta.run_id); setClientName(meta.client_name)
    const dataResp = await fetch(`${API_BASE}/runs/${meta.run_id}/data`)
    const dataJson = await dataResp.json()
    const grouped = {}
    for (const r of dataJson.data) {
      const t = new Date(r.time)
      if (!grouped[r.parameter]) grouped[r.parameter] = { x: [], y: [], name: r.parameter }
      grouped[r.parameter].x.push(t); grouped[r.parameter].y.push(r.value)
    }
    const traces = Object.values(grouped)
    const layout = { title: `Run ${dataJson.run_id} — ${dataJson.client_name}`, xaxis:{title:'Time'}, yaxis:{title:'Value'}, margin:{t:40,r:10,b:60,l:60}, legend:{orientation:'h'} }
    Plotly.newPlot('chart', traces, layout, { responsive: true })
    setStatus('Done.')
  }
  return (<div className="max-w-5xl mx-auto p-6">
    <h1 className="text-2xl font-bold mb-4">Boston Bioprocess — Timeseries Viewer</h1>
    <form onSubmit={handleSubmit} className="bg-white rounded-2xl shadow p-4 flex flex-col gap-3">
      <div><label className="block text-sm font-medium mb-1">CSV file</label><input type="file" name="csvfile" accept=".csv" className="block w-full"/></div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div><label className="block text-sm font-medium mb-1">Pump1</label>
          <select value={pump1} onChange={e=>setPump1(e.target.value)} className="w-full border rounded p-2">
            <option>Glucose</option><option>Glycerol</option></select></div>
        <div><label className="block text-sm font-medium mb-1">Pump2</label>
          <select value={pump2} onChange={e=>setPump2(e.target.value)} className="w-full border rounded p-2">
            <option>Base</option><option>Acid</option></select></div>
      </div>
      <button className="bg-black text-white rounded-xl px-4 py-2 w-fit">Upload & Visualize</button>
    </form>
    <p className="mt-3 text-sm text-gray-600">{status}</p>
    <div id="chart" className="mt-6 bg-white rounded-2xl shadow p-4" style={{height: '520px'}}></div>
    {runId && <p className="mt-2 text-xs text-gray-500">Run: {runId} | Client: {clientName}</p>}
  </div>)
}

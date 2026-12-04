import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, BarChart, Bar, Cell, PieChart, Pie } from 'recharts'
import { Radio } from 'lucide-react'
import { titleCase, categoryLabel } from './Common'

export const COLORS = { AUTHORIZED: '#57c9db', UNAUTHORIZED: '#e9a257', SUSPICIOUS: '#ee7182', ABNORMAL: '#a5a0e6', CRITICAL: '#ee7182', HIGH: '#e9a257', MEDIUM: '#e1c269', LOW: '#7a90a8', UNAUTHORIZED_DEVICE: '#e9a257', MAC_MISMATCH: '#ee7182', ABNORMAL_COMMUNICATION: '#a5a0e6' }
const tooltipStyle = { background: '#17212e', border: '1px solid #344254', borderRadius: 8, color: '#e7edf5', fontSize: 12 }
const axis = { fill: '#8c9bb0', fontSize: 10, fontFamily: 'IBM Plex Mono' }

export function ActivityChart({ timeline = [], showIncidents = false, hours = 24 }) {
  const data = timeline.map(point => ({ ...point, flagged: point.unauthorized + point.suspicious + point.abnormal,
    label: new Date(point.timestamp).toLocaleString([], hours > 24 ? { month: 'short', day: 'numeric' } : { hour: '2-digit', minute: '2-digit', hour12: false }) }))
  const hasData = timeline.some(item => item.authorized + item.unauthorized + item.suspicious + item.abnormal + item.incidents > 0)
  return <div className="activity-chart" role="img" aria-label={`${showIncidents ? 'Incidents' : 'Heartbeat messages'} over the selected time range. ${hasData ? 'Explore points for counts.' : 'No events received.'}`}><ResponsiveContainer width="100%" height="100%"><AreaChart data={data} margin={{ top: 15, right: 12, bottom: 0, left: -22 }}><defs><linearGradient id={showIncidents ? 'incident-fill' : 'traffic-fill'} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={showIncidents ? '#e9a257' : '#57c9db'} stopOpacity={0.16} /><stop offset="100%" stopColor="#57c9db" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#223040" vertical={false} strokeDasharray="3 4" /><XAxis dataKey="label" axisLine={false} tickLine={false} minTickGap={45} tick={axis} dy={7} /><YAxis allowDecimals={false} domain={[0, dataMax => Math.max(4, dataMax)]} axisLine={false} tickLine={false} tick={axis} /><Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#aab9cd' }} />{showIncidents ? <Area type="monotone" dataKey="incidents" name="Incidents" stroke="#e9a257" fill="url(#incident-fill)" strokeWidth={2} isAnimationActive={false} /> : <><Area type="monotone" dataKey="authorized" name="Authorized" stroke="#57c9db" fill="url(#traffic-fill)" strokeWidth={2} isAnimationActive={false} /><Area type="monotone" dataKey="flagged" name="Flagged activity" stroke="#e9a257" fill="transparent" strokeWidth={2} isAnimationActive={false} /></>}</AreaChart></ResponsiveContainer>{!hasData && <div className="chart-empty"><Radio size={18} /><span>Waiting for incoming telemetry</span></div>}</div>
}

export function ActivityBreakdown({ activity = {} }) {
  const data = Object.entries(activity).map(([name, value]) => ({ name, value }))
  const total = data.reduce((sum, item) => sum + item.value, 0)
  return <div className="breakdown"><div className="donut-wrap"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={total ? data : [{ name: 'No events', value: 1 }]} dataKey="value" innerRadius={62} outerRadius={74} startAngle={90} endAngle={-270} stroke="none" paddingAngle={total ? 3 : 0} isAnimationActive={false}>{total ? data.map(item => <Cell key={item.name} fill={COLORS[item.name]} />) : <Cell fill="#23303f" />}</Pie>{!!total && <Tooltip contentStyle={tooltipStyle} formatter={(value, name) => [value, titleCase(name)]} />}</PieChart></ResponsiveContainer><div className="donut-center"><strong>{total.toLocaleString()}</strong><span>total events</span></div></div><div className="breakdown-legend">{data.map(item => <div key={item.name}><span><i style={{ background: COLORS[item.name] }} />{titleCase(item.name)}</span><strong>{item.value.toLocaleString()}</strong></div>)}</div></div>
}

export function DistributionChart({ values = {}, category = false }) {
  const data = Object.entries(values).map(([key, value]) => ({ key, name: category ? categoryLabel(key) : titleCase(key), value }))
  return <div className="distribution-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={data} layout="vertical" margin={{ top: 10, right: 28, left: 0, bottom: 0 }}><CartesianGrid stroke="#223040" horizontal={false} strokeDasharray="3 4" /><XAxis type="number" allowDecimals={false} axisLine={false} tickLine={false} tick={axis} domain={[0, max => Math.max(max, 4)]} /><YAxis type="category" dataKey="name" width={category ? 146 : 75} axisLine={false} tickLine={false} tick={{ ...axis, fontFamily: 'IBM Plex Sans' }} /><Tooltip contentStyle={tooltipStyle} cursor={{ fill: '#ffffff05' }} /><Bar dataKey="value" name="Incidents" barSize={14} radius={[0, 3, 3, 0]} isAnimationActive={false}>{data.map(item => <Cell key={item.key} fill={COLORS[item.key]} />)}</Bar></BarChart></ResponsiveContainer></div>
}


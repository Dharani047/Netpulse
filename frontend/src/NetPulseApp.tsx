import { useEffect, useState, type FormEvent } from 'react'
import {
  Activity,
  AlertCircle,
  Bell,
  Check,
  CircleAlert,
  Clock3,
  LayoutDashboard,
  MapPin,
  Network,
  Plus,
  Power,
  RefreshCw,
  Router,
  Search,
  Server,
  ShieldCheck,
  X,
  type LucideIcon,
} from 'lucide-react'
import { API_BASE_URL, apiGet, apiPatch, apiPost } from './api/client'
import type {
  Alert,
  Device,
  DeviceCreateInput,
  DeviceStatus,
  DeviceSummary,
  DeviceType,
} from './api/types'

type Health = { status: string }
type DeviceFilter = 'all' | DeviceStatus

const deviceIcons: Record<DeviceType, LucideIcon> = {
  router: Router,
  switch: Network,
  server: Server,
}

const emptySummary: DeviceSummary = {
  total_devices: 0,
  online_count: 0,
  offline_count: 0,
  device_types: [],
}

const emptyForm = {
  device_id: '',
  name: '',
  device_type: 'router' as DeviceType,
  ip_address: '',
  location: '',
}

function displayTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Unknown time'
  return new Intl.DateTimeFormat('en', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Something went wrong. Try again.'
}

function NetPulseApp() {
  const [summary, setSummary] = useState(emptySummary)
  const [devices, setDevices] = useState<Device[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [apiConnected, setApiConnected] = useState(false)
  const [isLoaded, setIsLoaded] = useState(false)
  const [isRefreshing, setIsRefreshing] = useState(true)
  const [reloadKey, setReloadKey] = useState(0)
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)
  const [loadError, setLoadError] = useState('')
  const [actionError, setActionError] = useState('')
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<DeviceFilter>('all')
  const [isFormOpen, setIsFormOpen] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [isSaving, setIsSaving] = useState(false)
  const [busyDeviceId, setBusyDeviceId] = useState('')

  useEffect(() => {
    let active = true

    Promise.all([
      apiGet<Health>('/health'),
      apiGet<DeviceSummary>('/devices/summary'),
      apiGet<Device[]>('/devices'),
      apiGet<Alert[]>('/alerts'),
    ])
      .then(([health, nextSummary, nextDevices, nextAlerts]) => {
        if (!active) return
        setApiConnected(health.status === 'ok')
        setSummary(nextSummary)
        setDevices(nextDevices)
        setAlerts(nextAlerts)
        setLastUpdated(new Date())
        setLoadError('')
      })
      .catch((error: unknown) => {
        if (!active) return
        setApiConnected(false)
        setLoadError(errorMessage(error))
      })
      .finally(() => {
        if (!active) return
        setIsLoaded(true)
        setIsRefreshing(false)
      })

    return () => {
      active = false
    }
  }, [reloadKey])

  useEffect(() => {
    const timer = window.setInterval(() => {
      setIsRefreshing(true)
      setReloadKey((key) => key + 1)
    }, 30_000)
    return () => window.clearInterval(timer)
  }, [])

  const visibleDevices = devices.filter((device) => {
    const matchesStatus = filter === 'all' || device.status === filter
    const searchable = `${device.device_id} ${device.name} ${device.ip_address} ${device.location ?? ''}`
    return matchesStatus && searchable.toLowerCase().includes(query.trim().toLowerCase())
  })

  function refresh() {
    setActionError('')
    setIsRefreshing(true)
    setReloadKey((key) => key + 1)
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsSaving(true)
    setActionError('')
    const payload: DeviceCreateInput = {
      device_id: form.device_id.trim(),
      name: form.name.trim(),
      device_type: form.device_type,
      ip_address: form.ip_address.trim(),
      status: 'online',
      location: form.location.trim() || null,
    }

    try {
      await apiPost<Device, DeviceCreateInput>('/devices', payload)
      setIsFormOpen(false)
      setForm(emptyForm)
      refresh()
    } catch (error) {
      setActionError(errorMessage(error))
    } finally {
      setIsSaving(false)
    }
  }

  async function toggleDevice(device: Device) {
    const nextStatus: DeviceStatus = device.status === 'online' ? 'offline' : 'online'
    setBusyDeviceId(device.device_id)
    setActionError('')
    try {
      await apiPatch<Device, { status: DeviceStatus }>(
        `/devices/${encodeURIComponent(device.device_id)}/status`,
        { status: nextStatus },
      )
      refresh()
    } catch (error) {
      setActionError(errorMessage(error))
    } finally {
      setBusyDeviceId('')
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#overview" aria-label="NetPulse overview">
          <span className="brand-mark"><Activity size={21} strokeWidth={2.2} /></span>
          <span className="brand-name">netpulse<span>NETWORK OPS</span></span>
        </a>

        <p className="nav-caption">MONITORING</p>
        <nav className="primary-nav" aria-label="Primary navigation">
          <a className="nav-link is-active" href="#overview"><LayoutDashboard size={17} /> Overview</a>
          <a className="nav-link" href="#devices"><Network size={17} /> Devices <span className="nav-count">{summary.total_devices}</span></a>
          <a className="nav-link" href="#alerts"><Bell size={17} /> Alerts <span className="nav-count">{alerts.length}</span></a>
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-status-icon"><ShieldCheck size={17} /></div>
          <div><strong>NetPulse API</strong><span>Local environment</span></div>
          <span className={`status-led ${apiConnected ? 'is-online' : 'is-offline'}`} />
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><span className="breadcrumb-divider">/</span><strong>Network overview</strong></div>
          <div className="topbar-right">
            <span className={`connection-pill ${apiConnected ? 'connected' : 'disconnected'}`}>
              <span className="status-led" />{apiConnected ? 'API connected' : 'API unavailable'}
            </span>
            <a className="docs-link" href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer" aria-label="Open API docs">
              API docs <span aria-hidden="true">↗</span>
            </a>
          </div>
        </header>

        <main className="content" id="overview">
          <section className="page-heading">
            <div>
              <p className="eyebrow">LIVE NETWORK STATUS</p>
              <h1>Network overview</h1>
              <p className="page-subtitle">A clear view of your devices and the events that need attention.</p>
            </div>
            <div className="heading-actions">
              <span className="last-updated"><Clock3 size={14} />{lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : 'Waiting for API'}</span>
              <button className="icon-button" type="button" onClick={refresh} disabled={isRefreshing} title="Refresh data" aria-label="Refresh data">
                <RefreshCw size={17} className={isRefreshing ? 'spin' : ''} />
              </button>
              <button className="primary-button" type="button" onClick={() => { setActionError(''); setIsFormOpen(true) }}>
                <Plus size={17} /> Register device
              </button>
            </div>
          </section>

          {(loadError || actionError) && (
            <div className="error-banner" role="alert">
              <AlertCircle size={17} />
              <span>{actionError || `Could not load NetPulse data: ${loadError}`}</span>
              {loadError && <button type="button" onClick={refresh}>Retry</button>}
              <button className="dismiss-error" type="button" aria-label="Dismiss error" onClick={() => setActionError('')}><X size={15} /></button>
            </div>
          )}

          <section className="metric-grid" aria-label="Network summary">
            <article className="metric-card metric-total">
              <div className="metric-top"><span>Total devices</span><span className="metric-icon"><Network size={17} /></span></div>
              <strong>{summary.total_devices}</strong>
              <span className="metric-note">Across your network</span>
            </article>
            <article className="metric-card metric-online">
              <div className="metric-top"><span>Online</span><span className="metric-icon"><Check size={17} /></span></div>
              <strong>{summary.online_count}</strong>
              <span className="metric-note">{summary.total_devices ? `${Math.round((summary.online_count / summary.total_devices) * 100)}% of devices` : 'No devices registered'}</span>
            </article>
            <article className="metric-card metric-offline">
              <div className="metric-top"><span>Offline</span><span className="metric-icon"><Power size={17} /></span></div>
              <strong>{summary.offline_count}</strong>
              <span className="metric-note">{summary.offline_count ? 'Requires attention' : 'Everything is reachable'}</span>
            </article>
            <article className="metric-card metric-alerts">
              <div className="metric-top"><span>Alert events</span><span className="metric-icon"><Bell size={17} /></span></div>
              <strong>{alerts.length}</strong>
              <span className="metric-note">Recorded transitions</span>
            </article>
          </section>

          {!apiConnected && isLoaded && (
            <section className="connect-banner" aria-label="API connection help">
              <div className="connect-symbol"><CircleAlert size={19} /></div>
              <div><strong>Backend connection unavailable</strong><span>Start FastAPI at localhost:8000, then refresh this view.</span></div>
              <button type="button" className="secondary-button" onClick={refresh}><RefreshCw size={15} /> Try again</button>
            </section>
          )}

          <section className="workspace-grid">
            <div className="devices-panel" id="devices">
              <div className="section-heading">
                <div><p className="section-kicker">INVENTORY</p><h2>Devices <span className="heading-count">{summary.total_devices}</span></h2></div>
                <button className="text-button" type="button" onClick={() => { setFilter('all'); setQuery('') }}>View all</button>
              </div>
              <div className="device-toolbar">
                <label className="search-box">
                  <Search size={16} />
                  <input aria-label="Search devices" placeholder="Search devices..." value={query} onChange={(event) => setQuery(event.target.value)} />
                </label>
                <div className="filter-tabs" role="group" aria-label="Filter devices by status">
                  {(['all', 'online', 'offline'] as const).map((value) => (
                    <button key={value} type="button" aria-pressed={filter === value} className={filter === value ? 'selected' : ''} onClick={() => setFilter(value)}>
                      {value === 'all' ? 'All' : value === 'online' ? 'Online' : 'Offline'}
                    </button>
                  ))}
                </div>
              </div>

              <div className="table-scroll">
                <table className="device-table">
                  <thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>LOCATION</th><th>STATUS</th><th><span className="sr-only">Actions</span></th></tr></thead>
                  <tbody>
                    {!isLoaded && Array.from({ length: 4 }, (_, index) => (
                      <tr key={`loading-${index}`} className="loading-row"><td colSpan={6}><span /></td></tr>
                    ))}
                    {isLoaded && visibleDevices.map((device) => {
                      const TypeIcon = deviceIcons[device.device_type]
                      const nextStatus = device.status === 'online' ? 'offline' : 'online'
                      return (
                        <tr key={device.device_id}>
                          <td><div className="device-name-cell"><span className={`device-avatar ${device.device_type}`}><TypeIcon size={16} /></span><span><strong>{device.name}</strong><small>{device.device_id}</small></span></div></td>
                          <td><span className="type-label">{device.device_type}</span></td>
                          <td><code className="ip-address">{device.ip_address}</code></td>
                          <td><span className="location-label">{device.location ? <><MapPin size={13} />{device.location}</> : <span className="muted-value">Not set</span>}</span></td>
                          <td><span className={`device-status ${device.status}`}><span />{device.status}</span></td>
                          <td><button className="row-action" type="button" onClick={() => void toggleDevice(device)} disabled={busyDeviceId === device.device_id || !apiConnected} aria-label={`Set ${device.name} ${nextStatus}`} title={`Set ${nextStatus}`}>
                            {busyDeviceId === device.device_id ? <RefreshCw size={15} className="spin" /> : <Power size={15} />}
                          </button></td>
                        </tr>
                      )
                    })}
                    {isLoaded && visibleDevices.length === 0 && (
                      <tr><td colSpan={6}><div className="empty-table"><span className="empty-icon"><Network size={19} /></span><strong>{devices.length ? 'No matching devices' : 'No devices registered yet'}</strong><span>{devices.length ? 'Try another search or status filter.' : 'Register a device to start monitoring your network.'}</span>{!devices.length && <button type="button" className="text-button" onClick={() => setIsFormOpen(true)}>Register your first device</button>}</div></td></tr>
                    )}
                  </tbody>
                </table>
              </div>
              <footer className="table-footer"><span>Showing {visibleDevices.length} of {summary.total_devices} devices</span><span className="table-live"><span /> Live data</span></footer>
            </div>

            <aside className="alerts-panel" id="alerts">
              <div className="section-heading alerts-heading">
                <div><p className="section-kicker">EVENT STREAM</p><h2>Recent alerts <span className="heading-count">{alerts.length}</span></h2></div>
                <span className="alert-pulse" aria-label="Alert stream active"><span /></span>
              </div>
              {alerts.length > 0 ? (
                <div className="alert-list">
                  {alerts.slice().reverse().slice(0, 8).map((alert, index) => (
                    <article className="alert-item" key={`${alert.device_id}-${alert.timestamp}-${index}`}>
                      <span className="alert-marker"><Power size={14} /></span>
                      <div className="alert-copy"><strong>{alert.device_id}</strong><p>{alert.message}</p><time dateTime={alert.timestamp}>{displayTime(alert.timestamp)}</time></div>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="empty-alerts"><span className="empty-icon"><Bell size={18} /></span><strong>No alerts recorded</strong><span>Offline transitions will appear here.</span></div>
              )}
              <div className="alert-footnote"><span className="alert-footnote-dot" /> Alerts are created on online-to-offline transitions.</div>
            </aside>
          </section>

          <footer className="page-footer"><span>NETPULSE MONITORING</span><span>{apiConnected ? 'Connected to local API' : 'Waiting for backend'} · Auto-refreshes every 30 seconds</span></footer>
        </main>
      </div>

      {isFormOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setIsFormOpen(false) }}>
          <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title">
            <header className="dialog-heading"><div><p className="section-kicker">DEVICE INVENTORY</p><h2 id="dialog-title">Register a device</h2></div><button className="icon-button" type="button" onClick={() => setIsFormOpen(false)} aria-label="Close dialog"><X size={18} /></button></header>
            <form className="device-form" onSubmit={(event) => void submitDevice(event)}>
              <label>Device ID<input required maxLength={64} placeholder="e.g. RTR-101" value={form.device_id} onChange={(event) => setForm((current) => ({ ...current, device_id: event.target.value }))} /></label>
              <label>Device name<input required maxLength={255} placeholder="e.g. Branch Router" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} /></label>
              <div className="form-row">
                <label>Type<select value={form.device_type} onChange={(event) => setForm((current) => ({ ...current, device_type: event.target.value as DeviceType }))}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
                <label>IPv4 address<input required inputMode="decimal" placeholder="192.168.10.1" value={form.ip_address} onChange={(event) => setForm((current) => ({ ...current, ip_address: event.target.value }))} /></label>
              </div>
              <label>Location <span className="optional-label">OPTIONAL</span><input maxLength={255} placeholder="e.g. North wing" value={form.location} onChange={(event) => setForm((current) => ({ ...current, location: event.target.value }))} /></label>
              {actionError && <p className="form-error" role="alert">{actionError}</p>}
              <div className="dialog-actions"><button className="secondary-button" type="button" onClick={() => setIsFormOpen(false)}>Cancel</button><button className="primary-button" type="submit" disabled={isSaving || !apiConnected}>{isSaving ? <RefreshCw size={16} className="spin" /> : <Plus size={16} />}{isSaving ? 'Registering...' : 'Register device'}</button></div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}

export default NetPulseApp

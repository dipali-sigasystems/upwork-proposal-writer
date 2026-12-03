import { useState, useEffect, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  Clock, Calendar, Copy, Check, Sparkles, RefreshCw, Loader2,
  ArrowLeft, MessageSquare, Briefcase, Zap, Info, MessageCircle
} from 'lucide-react'
import { getProfiles, generateFollowUps } from '../services/api'
import toast from 'react-hot-toast'

function formatApiError(err) {
  const detail = err?.response?.data?.detail
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join(' ')
  }
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  return err?.message || 'Follow-up generation failed'
}

export default function FollowUpPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const autoTriggeredRef = useRef(false)

  const [profiles, setProfiles] = useState([])
  const [selectedProfileId, setSelectedProfileId] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [originalProposal, setOriginalProposal] = useState('')
  const [clientName, setClientName] = useState('')
  const [communicationHistory, setCommunicationHistory] = useState('')
  const [hasClientReply, setHasClientReply] = useState(false)

  const [loading, setLoading] = useState(false)
  const [followUpData, setFollowUpData] = useState(null)
  const [editable48h, setEditable48h] = useState('')
  const [editable5d, setEditable5d] = useState('')
  const [copiedKey, setCopiedKey] = useState(null)

  const triggerGenerate = async (
    pId,
    title,
    desc,
    proposal,
    cName,
    commHistory = '',
    clientReplied = false
  ) => {
    if (!pId) {
      toast.error('Please select a freelancer profile.')
      return
    }
    if (!title?.trim() || title.trim().length < 3) {
      toast.error('Job title must be at least 3 characters.')
      return
    }
    if (!desc?.trim() || desc.trim().length < 10) {
      toast.error('Job description must be at least 10 characters.')
      return
    }

    setLoading(true)
    try {
      const res = await generateFollowUps({
        profile_id: pId,
        job_title: title.trim(),
        job_description: desc.trim(),
        original_proposal: (proposal || '').trim(),
        client_name: (cName || '').trim(),
        communication_history: (commHistory || '').trim(),
        has_client_reply: Boolean(clientReplied),
      })

      setFollowUpData(res.data)
      const msgs = res.data.messages || []
      const m48 = msgs.find((m) => m.timing_type === '48_hour')?.message || ''
      const m5d = msgs.find((m) => m.timing_type === '5_day')?.message || ''
      setEditable48h(m48)
      setEditable5d(m5d)

      toast.success('Follow-up sequences generated!')
    } catch (err) {
      console.error('Follow-up generation error:', err)
      toast.error(formatApiError(err))
    } finally {
      setLoading(false)
    }
  }

  // Load profiles and initialize from navigation state (ProposalPage -> FollowUpPage)
  useEffect(() => {
    getProfiles()
      .then(({ data }) => {
        const list = Array.isArray(data) ? data : []
        setProfiles(list)

        const state = location.state || {}
        const resolvedProfileId = state.profileId || (list.length > 0 ? list[0].id : '')
        if (resolvedProfileId) {
          setSelectedProfileId(resolvedProfileId)
        }

        if (state.jobTitle) setJobTitle(state.jobTitle)
        if (state.jobDescription) setJobDescription(state.jobDescription)
        if (state.proposal) setOriginalProposal(state.proposal)
        if (state.clientName) setClientName(state.clientName)
        if (state.communicationHistory) setCommunicationHistory(state.communicationHistory)
        if (typeof state.hasClientReply === 'boolean') setHasClientReply(state.hasClientReply)

        if (
          !autoTriggeredRef.current &&
          state.jobTitle?.trim()?.length >= 3 &&
          state.jobDescription?.trim()?.length >= 10 &&
          resolvedProfileId
        ) {
          autoTriggeredRef.current = true
          triggerGenerate(
            resolvedProfileId,
            state.jobTitle,
            state.jobDescription,
            state.proposal || '',
            state.clientName || '',
            state.communicationHistory || '',
            Boolean(state.hasClientReply)
          )
        }
      })
      .catch((err) => {
        console.error('Failed to load profiles:', err)
        toast.error('Could not load freelancer profiles.')
      })
  }, [])

  const handleManualSubmit = (e) => {
    e.preventDefault()
    triggerGenerate(
      selectedProfileId,
      jobTitle,
      jobDescription,
      originalProposal,
      clientName,
      communicationHistory,
      hasClientReply
    )
  }

  const handleCopy = (text, key) => {
    if (!text?.trim()) return
    navigator.clipboard.writeText(text.trim())
    setCopiedKey(key)
    toast.success(`Copied ${key === '48h' ? '48-hour' : '5-day'} follow-up message!`)
    setTimeout(() => setCopiedKey(null), 2500)
  }

  const countWords = (text) => (text?.trim() ? text.trim().split(/\s+/).length : 0)

  const msg48Meta = followUpData?.messages?.find((m) => m.timing_type === '48_hour')
  const msg5dMeta = followUpData?.messages?.find((m) => m.timing_type === '5_day')

  return (
    <div className="max-w-5xl mx-auto space-y-8 pb-16">
      {/* ── Page Header ─────────────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <button
            onClick={() => (location.state?.proposal ? navigate(-1) : navigate('/proposal'))}
            className="btn-subtle mb-2 text-slate-500 hover:text-slate-800 -ml-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Proposal Studio</span>
          </button>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-black text-slate-900 tracking-tight">
              Automated Follow-Up Messages
            </h1>
            <span className="badge bg-purple-100 text-purple-700 text-xs font-bold border border-purple-200">
              48h &amp; 5d Sequences
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1 max-w-2xl">
            Generates personalized, non-needy 48-hour and 5-day follow-ups tailored to the job requirements, your submitted proposal, and any prior client replies.
          </p>
        </div>
      </div>

      {/* ── Input Form ──────────────────────────────────────────────── */}
      <form onSubmit={handleManualSubmit} className="card p-6 space-y-5 bg-white border border-slate-200/80 shadow-xs">
        <div className="flex items-center gap-2 pb-2 border-b border-slate-100">
          <Sparkles className="w-4 h-4 text-orange-500" />
          <h2 className="text-sm font-bold text-slate-900">Job, Proposal &amp; Communication Context</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Sending As (Freelancer) *</label>
            <select
              value={selectedProfileId}
              onChange={(e) => setSelectedProfileId(e.target.value)}
              className="select text-xs font-medium"
              required
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} — {p.title} (${p.hourly_rate}/hr)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="label">Client Name (Optional)</label>
            <input
              type="text"
              placeholder="e.g. John or Sarah (if mentioned in job post)"
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
              className="input text-xs"
            />
          </div>
        </div>

        <div>
          <label className="label">Job Title *</label>
          <input
            type="text"
            placeholder="e.g. Senior Python Developer for Vector Search App"
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            className="input text-xs"
            required
          />
        </div>

        <div>
          <label className="label">Job Description *</label>
          <textarea
            rows={4}
            placeholder="Paste the client's job requirements..."
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            className="textarea text-xs leading-relaxed"
            required
          />
        </div>

        <div>
          <label className="label">Original Proposal Sent (Optional)</label>
          <textarea
            rows={3}
            placeholder="Paste the proposal you submitted so follow-ups avoid repeating it..."
            value={originalProposal}
            onChange={(e) => setOriginalProposal(e.target.value)}
            className="textarea text-xs font-mono text-slate-600"
          />
        </div>

        {/* ── Previous Client Communication ── */}
        <div className="bg-slate-50/80 border border-slate-200/80 rounded-xl p-4 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <label className="label mb-0 flex items-center gap-1.5">
              <MessageCircle className="w-3.5 h-3.5 text-orange-500" />
              <span>Previous Client Communication (Optional)</span>
            </label>
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={hasClientReply}
                onChange={(e) => setHasClientReply(e.target.checked)}
                className="rounded border-slate-300 text-orange-500 focus:ring-orange-500"
              />
              <span>Client has already replied</span>
            </label>
          </div>
          <textarea
            rows={3}
            placeholder="Paste any prior messages or client replies (e.g. 'Client: Interested, can you share timeline and API experience?')..."
            value={communicationHistory}
            onChange={(e) => setCommunicationHistory(e.target.value)}
            className="textarea text-xs leading-relaxed bg-white"
          />
          <p className="helper-text">
            When a client reply is present, both follow-ups automatically switch from cold reminders to reply-aware continuations.
          </p>
        </div>

        <div className="flex justify-end pt-1">
          <button
            type="submit"
            disabled={loading}
            className="btn-primary py-2.5 px-6 text-xs font-bold shadow-sm"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Crafting Follow-Up Sequences...</span>
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4" />
                <span>Generate Follow-Up Sequences</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* ── Generated Follow-Up Messages ────────────────────────────── */}
      {followUpData && (
        <div className="space-y-6">
          {followUpData.ai_fallback && (
            <div className="flex items-start gap-2.5 bg-amber-50 border border-amber-300 text-amber-900 rounded-xl p-3.5 text-xs">
              <Info className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <p className="font-bold">AI generation failed: showing template draft</p>
                {followUpData.ai_error && (
                  <p className="text-amber-800 mt-0.5">{followUpData.ai_error}</p>
                )}
              </div>
            </div>
          )}
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-orange-500" />
              <span>Personalized Follow-Up Sequence for {followUpData.freelancer_name}</span>
            </h2>
            <span className="text-xs text-slate-500">Click any message to edit before copying</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* ── 48-Hour Message Card ── */}
            <div className="card p-5 space-y-4 bg-white border-2 border-blue-200/90 shadow-sm rounded-2xl flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-extrabold bg-blue-100 text-blue-800 border border-blue-300">
                    <Clock className="w-3.5 h-3.5 text-blue-600" />
                    {msg48Meta?.timing_label || '48-Hour Follow-Up'}
                  </span>
                  <span className="text-[11px] font-semibold text-slate-500">
                    {countWords(editable48h)} words
                  </span>
                </div>

                {msg48Meta?.subject_hint && (
                  <p className="text-[11px] text-slate-500">
                    <strong className="text-slate-700">Topic hint:</strong> {msg48Meta.subject_hint}
                  </p>
                )}

                <div className="bg-blue-50/70 border border-blue-200 rounded-xl p-3 text-xs text-blue-900 leading-relaxed space-y-1.5">
                  <strong className="font-bold flex items-center gap-1">
                    <Zap className="w-3.5 h-3.5 text-blue-600 shrink-0" />
                    Strategy
                  </strong>
                  <p>{msg48Meta?.strategy_note}</p>
                </div>

                <div>
                  <label className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-1">
                    48-Hour Follow-Up (Editable)
                  </label>
                  <textarea
                    rows={8}
                    value={editable48h}
                    onChange={(e) => setEditable48h(e.target.value)}
                    className="textarea text-xs leading-relaxed text-slate-800 bg-slate-50/60 border-slate-200 focus:bg-white font-sans w-full"
                  />
                </div>
              </div>

              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => handleCopy(editable48h, '48h')}
                  className={`w-full py-2.5 text-xs font-bold flex items-center justify-center gap-1.5 shadow-sm ${followUpData?.ai_fallback ? 'btn-secondary border-amber-300 text-amber-800 hover:bg-amber-50' : 'btn-primary bg-blue-600 hover:bg-blue-700'}`}
                >
                  {copiedKey === '48h' ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                  <span>
                    {copiedKey === '48h'
                      ? 'Copied to Clipboard!'
                      : followUpData?.ai_fallback
                        ? 'Do not send: draft from template'
                        : 'Copy 48-Hour Message'}
                  </span>
                </button>
              </div>
            </div>

            {/* ── 5-Day Message Card ── */}
            <div className="card p-5 space-y-4 bg-white border-2 border-purple-200/90 shadow-sm rounded-2xl flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-extrabold bg-purple-100 text-purple-800 border border-purple-300">
                    <Calendar className="w-3.5 h-3.5 text-purple-600" />
                    {msg5dMeta?.timing_label || '5-Day Follow-Up'}
                  </span>
                  <span className="text-[11px] font-semibold text-slate-500">
                    {countWords(editable5d)} words
                  </span>
                </div>

                {msg5dMeta?.subject_hint && (
                  <p className="text-[11px] text-slate-500">
                    <strong className="text-slate-700">Topic hint:</strong> {msg5dMeta.subject_hint}
                  </p>
                )}

                <div className="bg-purple-50/70 border border-purple-200 rounded-xl p-3 text-xs text-purple-900 leading-relaxed space-y-1.5">
                  <strong className="font-bold flex items-center gap-1">
                    <Briefcase className="w-3.5 h-3.5 text-purple-600 shrink-0" />
                    Strategy
                  </strong>
                  <p>{msg5dMeta?.strategy_note}</p>
                </div>

                <div>
                  <label className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-1">
                    5-Day Follow-Up (Editable)
                  </label>
                  <textarea
                    rows={8}
                    value={editable5d}
                    onChange={(e) => setEditable5d(e.target.value)}
                    className="textarea text-xs leading-relaxed text-slate-800 bg-slate-50/60 border-slate-200 focus:bg-white font-sans w-full"
                  />
                </div>
              </div>

              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => handleCopy(editable5d, '5d')}
                  className={`w-full py-2.5 text-xs font-bold flex items-center justify-center gap-1.5 shadow-sm ${followUpData?.ai_fallback ? 'btn-secondary border-amber-300 text-amber-800 hover:bg-amber-50' : 'btn-primary bg-purple-600 hover:bg-purple-700'}`}
                >
                  {copiedKey === '5d' ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                  <span>
                    {copiedKey === '5d'
                      ? 'Copied to Clipboard!'
                      : followUpData?.ai_fallback
                        ? 'Do not send: draft from template'
                        : 'Copy 5-Day Message'}
                  </span>
                </button>
              </div>
            </div>
          </div>

          {/* ── Best Practices Card ── */}
          <div className="bg-amber-50/80 border border-amber-200 rounded-2xl p-4 text-xs text-amber-950 space-y-2 shadow-2xs">
            <div className="font-bold flex items-center gap-1.5 text-amber-900">
              <Info className="w-4 h-4 text-amber-600" />
              <span>Upwork Follow-Up Etiquette Rules</span>
            </div>
            <ul className="list-disc pl-5 space-y-1 text-slate-700">
              <li><strong>Timing matters:</strong> Wait at least 48 hours before the first touchpoint. Clients need time to review initial proposals.</li>
              <li><strong>Always provide value:</strong> Never say <em>"Just checking in"</em> or <em>"Did you review my proposal?"</em>. Share a technical insight or portfolio link instead.</li>
              <li><strong>Keep it low-friction:</strong> Invite them to a casual 10-minute sounding board call with zero pressure so replying feels easy.</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}

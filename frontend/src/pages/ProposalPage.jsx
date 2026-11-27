import { useState, useEffect } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  FileText, Copy, Check, Sparkles, RefreshCw, Loader2,
  ArrowLeft, MessageSquareQuote, CheckCircle2, ChevronDown,
  Award, TrendingUp, ExternalLink, Briefcase, Zap, HelpCircle,
  Shield, Building2, Target, AlertTriangle, XCircle, Send, CheckSquare
} from 'lucide-react'
import { getProfiles, generateProposal } from '../services/api'
import toast from 'react-hot-toast'

// ── Reusable Confidence Assessment & Decision Card ───────────────────────────
function ConfidenceDecisionCard({ assessment }) {
  if (!assessment) return null

  const {
    confidence_level,
    decision,
    suitability_score,
    reasons = [],
    concerns = [],
    suggested_modifications = []
  } = assessment

  const decisionStyles = {
    'Send': {
      border: 'border-emerald-300',
      bg: 'bg-emerald-50/70',
      badgeBg: 'bg-emerald-100 text-emerald-800 border-emerald-300',
      icon: Send,
      label: 'Send',
    },
    'Send with Modifications': {
      border: 'border-amber-300',
      bg: 'bg-amber-50/70',
      badgeBg: 'bg-amber-100 text-amber-800 border-amber-300',
      icon: AlertTriangle,
      label: 'Send with Modifications',
    },
    'Do Not Send': {
      border: 'border-red-300',
      bg: 'bg-red-50/70',
      badgeBg: 'bg-red-100 text-red-800 border-red-300',
      icon: XCircle,
      label: 'Do Not Send',
    },
  }[decision] || {
    border: 'border-slate-300',
    bg: 'bg-slate-50',
    badgeBg: 'bg-slate-100 text-slate-800 border-slate-300',
    icon: HelpCircle,
    label: decision,
  }

  const confidenceStyles = {
    'High': 'bg-emerald-100 text-emerald-800 border-emerald-300',
    'Medium': 'bg-amber-100 text-amber-800 border-amber-300',
    'Low': 'bg-red-100 text-red-800 border-red-300',
  }[confidence_level] || 'bg-slate-100 text-slate-800 border-slate-300'

  const DecisionIcon = decisionStyles.icon

  return (
    <div className={`rounded-2xl border-2 ${decisionStyles.border} ${decisionStyles.bg} p-5 shadow-sm space-y-4`}>
      {/* Header: Decision Badge + Confidence Pill + Suitability Score */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-200/80">
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold border shadow-xs ${decisionStyles.badgeBg}`}>
            <DecisionIcon className="w-3.5 h-3.5" />
            Decision: {decisionStyles.label}
          </span>
          <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold border ${confidenceStyles}`}>
            <Shield className="w-3 h-3" />
            {confidence_level} Confidence
          </span>
        </div>

        {suitability_score !== undefined && suitability_score !== null && (
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-600 bg-white/80 border border-slate-200 px-3 py-1 rounded-full shrink-0 shadow-2xs">
            <Target className="w-3.5 h-3.5 text-orange-500" />
            <span>Suitability Fit: <strong className="text-slate-900 font-extrabold">{Math.round(suitability_score)}/100</strong></span>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Reasons (Positive signals) */}
        <div className="space-y-1.5 bg-white/80 border border-emerald-200/80 rounded-xl p-3.5 shadow-2xs">
          <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-900">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>Reasons & Alignment ({reasons.length})</span>
          </div>
          {reasons.length > 0 ? (
            <ul className="space-y-1 text-xs text-slate-700 pt-0.5">
              {reasons.map((r, i) => (
                <li key={i} className="flex items-start gap-1.5">
                  <span className="text-emerald-500 font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{r}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-400 italic">No specific positive signals highlighted.</p>
          )}
        </div>

        {/* Potential Concerns */}
        <div className="space-y-1.5 bg-white/80 border border-red-200/80 rounded-xl p-3.5 shadow-2xs">
          <div className="flex items-center gap-1.5 text-xs font-bold text-red-900">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0" />
            <span>Potential Concerns & Gaps ({concerns.length})</span>
          </div>
          {concerns.length > 0 ? (
            <ul className="space-y-1 text-xs text-slate-700 pt-0.5">
              {concerns.map((c, i) => (
                <li key={i} className="flex items-start gap-1.5">
                  <span className="text-red-500 font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{c}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-emerald-600 font-medium pt-0.5">No critical concerns identified.</p>
          )}
        </div>
      </div>

      {/* Suggested Modifications (shown for Send with Modifications or when modifications exist) */}
      {suggested_modifications.length > 0 && (
        <div className="bg-amber-50 border border-amber-300/90 rounded-xl p-3.5 space-y-2 shadow-2xs">
          <div className="flex items-center gap-1.5 text-xs font-bold text-amber-900">
            <CheckSquare className="w-4 h-4 text-amber-600 shrink-0" />
            <span>Suggested Actionable Modifications ({suggested_modifications.length})</span>
          </div>
          <ul className="space-y-1.5 text-xs text-amber-950">
            {suggested_modifications.map((mod, i) => (
              <li key={i} className="flex items-start gap-2 bg-white/70 border border-amber-200/80 rounded-lg p-2">
                <span className="font-bold text-amber-700 text-xs shrink-0 mt-0.5">{i + 1}.</span>
                <span className="leading-relaxed">{mod}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

const PROPOSAL_FORMATS = [
  {
    id: 'problem_solution',
    label: 'Problem-Solution',
    icon: '🎯',
    tag: 'Recommended',
    tagClass: 'bg-orange-100 text-orange-700',
    desc: 'Diagnoses client bottleneck, details technical solution, and gives a 3-step execution plan.'
  },
  {
    id: 'concise',
    label: 'Concise & Punchy',
    icon: '⚡',
    tag: '< 100 Words',
    tagClass: 'bg-emerald-100 text-emerald-700',
    desc: 'Ultra-direct value proposition for busy clients. Skips greetings and lengthy steps.'
  },
  {
    id: 'proof_first',
    label: 'Proof-First',
    icon: '🏆',
    tag: 'Metrics Lead',
    tagClass: 'bg-blue-100 text-blue-700',
    desc: 'Opens directly with measurable case study numbers and verified past client outcomes.'
  },
  {
    id: 'question_led',
    label: 'Question-Led',
    icon: '❓',
    tag: 'High Reply Rate',
    tagClass: 'bg-purple-100 text-purple-700',
    desc: 'Opens with 2 sharp diagnostic technical questions about their workflow to provoke a fast reply.'
  },
  {
    id: 'formal',
    label: 'Formal / Enterprise',
    icon: '🏢',
    tag: 'Corporate & $5k+',
    tagClass: 'bg-slate-100 text-slate-700',
    desc: 'Structured enterprise governance: covers security, test coverage, and staged milestones.'
  },
  {
    id: 'agency',
    label: 'Agency Pitch',
    icon: '🤝',
    tag: 'SiGa Guarantee',
    tagClass: 'bg-amber-100 text-amber-800',
    desc: 'Pitch as lead engineer backed by full agency engineering bench & zero-downtime guarantee.'
  },
]

export default function ProposalPage() {
  const location = useLocation()
  const navigate = useNavigate()

  const [profiles, setProfiles] = useState([])
  const [selectedProfileId, setSelectedProfileId] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [clientQuestions, setClientQuestions] = useState('')
  const [proposalFormat, setProposalFormat] = useState('problem_solution')

  const [generating, setGenerating] = useState(false)
  const [proposalData, setProposalData] = useState(null)
  const [proposalText, setProposalText] = useState('')
  const [copied, setCopied] = useState(false)

  // Load profiles and initialize from navigation state if present
  useEffect(() => {
    getProfiles()
      .then(({ data }) => {
        setProfiles(data || [])
        // Check if passed from Match page
        if (location.state?.selectedProfile?.id) {
          setSelectedProfileId(location.state.selectedProfile.id)
        } else if (data && data.length > 0) {
          setSelectedProfileId(data[0].id)
        }
      })
      .catch(() => toast.error('Could not load profiles'))

    if (location.state?.job) {
      setJobTitle(location.state.job.title || '')
      setJobDescription(location.state.job.description || '')
    }
  }, [location.state])

  // Automatically trigger proposal generation if state came from Match page
  useEffect(() => {
    if (location.state?.selectedProfile?.id && location.state?.job?.description) {
      handleGenerate(
        location.state.selectedProfile.id,
        'problem_solution',
        location.state.job.title || '',
        location.state.job.description || ''
      )
    }
  }, [location.state])

  const handleGenerate = async (targetProfileId, targetFormat, overrideTitle, overrideDesc) => {
    const profId = targetProfileId || selectedProfileId
    const fmt = targetFormat || proposalFormat
    const titleVal = overrideTitle !== undefined ? overrideTitle : jobTitle
    const descVal = overrideDesc !== undefined ? overrideDesc : jobDescription

    if (!profId) {
      toast.error('Please choose a freelancer')
      return
    }
    if (!titleVal.trim() || !descVal.trim()) {
      return
    }

    setGenerating(true)
    try {
      const questionsList = clientQuestions
        ? clientQuestions
            .split('\n')
            .map((q) => q.replace(/^\d+[\.\)]\s*/, '').trim())
            .filter(Boolean)
        : []

      const skillsList = location.state?.job?.requiredSkills || location.state?.job?.skills
      const skillsArray = Array.isArray(skillsList)
        ? skillsList
        : (typeof skillsList === 'string' && skillsList.trim()
            ? skillsList.split(',').map(s => s.trim()).filter(Boolean)
            : [])

      const { data } = await generateProposal({
        profile_id: profId,
        job_title: titleVal,
        job_description: descVal,
        screening_questions: questionsList,
        proposal_format: fmt,
        tone: 'confident',
        budget_or_rate: location.state?.job?.budget || null,
        deadline: location.state?.job?.deadline || null,
        required_skills: skillsArray,
      })

      setProposalData(data)
      setProposalText(data.proposal || '')
      toast.success(`Proposal generated in ${fmt.replace('_', ' ')} format!`)
    } catch (err) {
      toast.error('Could not generate proposal. Please try again.')
    } finally {
      setGenerating(false)
    }
  }

  const handleFormatChange = (newFormatId) => {
    setProposalFormat(newFormatId)
    if (proposalText || jobTitle.trim()) {
      handleGenerate(selectedProfileId, newFormatId)
    }
  }

  const handleCopy = () => {
    if (!proposalText.trim()) return
    navigator.clipboard.writeText(proposalText)
    setCopied(true)
    toast.success('Copied! Ready to paste into Upwork.')
    setTimeout(() => setCopied(false), 2500)
  }

  const selectedProfile = profiles.find((p) => p.id === selectedProfileId)
  const wordCount = proposalText.trim() ? proposalText.trim().split(/\s+/).length : 0

  return (
    <div className="max-w-4xl mx-auto space-y-8 pb-12">
      {/* Top Header */}
      <div className="flex items-center justify-between">
        <div>
          <button
            onClick={() => navigate('/')}
            className="btn-subtle mb-2 text-slate-500 hover:text-slate-800 -ml-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Job Matcher
          </button>
          <h1 className="page-title">AI Proposal Writer Agent</h1>
          <p className="page-subtitle">
            Synthesizes freelancer case studies and client requirements into 6 distinct Upwork proposal formats.
          </p>
        </div>
      </div>

      {/* Input Section */}
      <div className="card space-y-6">
        <h2 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
          1. Job & Freelancer Details
        </h2>

        {/* Freelancer selector */}
        <div>
          <label className="label">Writing proposal for *</label>
          <div className="relative">
            <select
              className="input appearance-none pr-10 font-medium text-slate-800"
              value={selectedProfileId}
              onChange={(e) => setSelectedProfileId(e.target.value)}
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} — {p.title.slice(0, 50)} (${p.hourly_rate}/hr) {p.specialized_role ? `[${p.specialized_role}]` : ''}
                </option>
              ))}
            </select>
            <ChevronDown className="w-4 h-4 text-slate-400 absolute right-4 top-4 pointer-events-none" />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4">
          <div>
            <label className="label">Job Title *</label>
            <input
              className="input"
              placeholder="e.g. AI Automation Specialist needed for n8n & HubSpot"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
            />
          </div>

          <div>
            <label className="label">Job Description *</label>
            <textarea
              className="textarea"
              rows={5}
              placeholder="Paste the Upwork job description here..."
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
            />
          </div>

          <div>
            <label className="label">Client Screening Questions (Optional)</label>
            <textarea
              className="textarea"
              rows={2}
              placeholder="Type client questions here (one per line)..."
              value={clientQuestions}
              onChange={(e) => setClientQuestions(e.target.value)}
            />
            <p className="helper-text">Our AI will automatically write tailored proof-based answers for each question.</p>
          </div>
        </div>

        {/* 6-Format Strategy Selection */}
        <div className="space-y-3 pt-2">
          <div className="flex items-center justify-between">
            <label className="label mb-0">Select Proposal Format & Strategy</label>
            <span className="text-[11px] text-slate-400">Click to switch or regenerate format</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {PROPOSAL_FORMATS.map((fmt) => {
              const isSelected = proposalFormat === fmt.id
              return (
                <button
                  key={fmt.id}
                  type="button"
                  onClick={() => handleFormatChange(fmt.id)}
                  className={`p-3.5 rounded-2xl border text-left transition-all relative flex flex-col justify-between ${
                    isSelected
                      ? 'border-orange-500 bg-orange-50/70 ring-2 ring-orange-500/20 shadow-sm'
                      : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/50'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-1 mb-1">
                      <span className="text-base">{fmt.icon}</span>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${fmt.tagClass}`}>
                        {fmt.tag}
                      </span>
                    </div>
                    <div className={`text-xs font-bold ${isSelected ? 'text-orange-900' : 'text-slate-800'}`}>
                      {fmt.label}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-1 leading-relaxed">
                      {fmt.desc}
                    </div>
                  </div>
                </button>
              )
            })}
          </div>
        </div>

        {/* Generate button */}
        <div className="pt-2 flex justify-end">
          <button
            onClick={() => handleGenerate(selectedProfileId, proposalFormat)}
            disabled={generating}
            className="btn-primary w-full sm:w-auto px-8 py-3 text-base shadow-sm"
          >
            {generating ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>Writing {PROPOSAL_FORMATS.find(f => f.id === proposalFormat)?.label}...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-5 h-5" />
                <span>{proposalText ? 'Regenerate Proposal' : 'Generate Proposal'}</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Generated Proposal Output */}
      {proposalData && (
        <div className="space-y-6 pt-2">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-200 pb-3">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-bold text-slate-900">
                  2. Generated Upwork Proposal
                </h2>
                <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-orange-100 text-orange-800 border border-orange-200">
                  {PROPOSAL_FORMATS.find(f => f.id === proposalFormat)?.label || proposalFormat}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                Optimized with first-person case studies and client preview hooks.
              </p>
            </div>

            <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
              <span className="bg-slate-100 px-2.5 py-1 rounded-lg">
                {wordCount} words
              </span>
              <span className="bg-slate-100 px-2.5 py-1 rounded-lg">
                ~{Math.max(1, Math.ceil(wordCount / 180))} min read
              </span>
            </div>
          </div>

          {/* Quick Format Switcher Tabs */}
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 text-xs">
            <span className="text-[11px] font-bold text-slate-400 shrink-0 mr-1">Switch Style:</span>
            {PROPOSAL_FORMATS.map((fmt) => (
              <button
                key={fmt.id}
                onClick={() => handleFormatChange(fmt.id)}
                className={`px-3 py-1.5 rounded-xl font-medium shrink-0 transition-all ${
                  proposalFormat === fmt.id
                    ? 'bg-orange-500 text-white font-bold shadow-sm'
                    : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {fmt.icon} {fmt.label}
              </button>
            ))}
          </div>

          {/* First 2 lines preview */}
          {proposalData.hook && (
            <div className="bg-orange-50/80 border border-orange-200 rounded-2xl p-4 space-y-1.5 shadow-sm">
              <div className="flex items-center gap-1.5 text-xs font-bold text-orange-800 uppercase tracking-wide">
                <MessageSquareQuote className="w-4 h-4 text-orange-600" />
                Upwork Inbox Preview (The First 2 Lines the Client Sees)
              </div>
              <p className="text-sm text-slate-800 font-medium italic leading-relaxed pt-1">
                "{proposalData.hook}"
              </p>
            </div>
          )}

          {/* Verified Case Study Proof Injected Card */}
          {((proposalData?.cited_projects && proposalData.cited_projects.length > 0) || location.state?.topProject) && (
            <div className="bg-gradient-to-br from-emerald-50/70 via-white to-slate-50 border border-emerald-200/90 rounded-2xl p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-7 h-7 rounded-lg bg-emerald-100 text-emerald-700 flex items-center justify-center font-bold">
                    <Award className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="text-xs font-bold text-emerald-950 uppercase tracking-wide">
                      Verified Case-Study Proof Injected
                    </h3>
                    <p className="text-[11px] text-emerald-800/80">
                      Top matching project from freelancer portfolio automatically embedded in proposal & screening answers.
                    </p>
                  </div>
                </div>
                <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-100/70 border border-emerald-300 px-2.5 py-0.5 rounded-full">
                  Vector Match Verified
                </span>
              </div>

              <div className="space-y-3 pt-1">
                {((proposalData?.cited_projects && proposalData.cited_projects.length > 0)
                  ? proposalData.cited_projects
                  : (location.state?.topProject ? [location.state.topProject] : [])
                ).map((proj, idx) => (
                  <div key={proj.id || idx} className="bg-white border border-emerald-100 rounded-xl p-4 shadow-sm space-y-2">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900 text-sm">{proj.title}</span>
                          {proj.client_industry && (
                            <span className="text-[10px] font-semibold text-slate-600 bg-slate-100 px-2 py-0.5 rounded-md">
                              {proj.client_industry}
                            </span>
                          )}
                        </div>
                        {proj.problem_statement && (
                          <p className="text-xs text-slate-600 mt-1 line-clamp-2">
                            <strong className="text-slate-700">Problem:</strong> {proj.problem_statement}
                          </p>
                        )}
                        {proj.solution_delivered && (
                          <p className="text-xs text-slate-600 mt-0.5 line-clamp-2">
                            <strong className="text-slate-700">Solution:</strong> {proj.solution_delivered}
                          </p>
                        )}
                      </div>

                      {proj.live_url && (
                        <a
                          href={proj.live_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-xs text-emerald-600 hover:text-emerald-800 flex items-center gap-1 font-semibold shrink-0"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          <span>View</span>
                        </a>
                      )}
                    </div>

                    {proj.measurable_outcome && (
                      <div className="flex items-center gap-2 bg-emerald-50 border border-emerald-200/80 rounded-lg px-3 py-1.5 text-xs text-emerald-800 font-medium">
                        <TrendingUp className="w-4 h-4 text-emerald-600 shrink-0" />
                        <span><strong>Outcome:</strong> {proj.measurable_outcome}</span>
                      </div>
                    )}

                    {proj.tech_stack && proj.tech_stack.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {proj.tech_stack.map((tech) => (
                          <span key={tech} className="px-2 py-0.5 bg-slate-100 text-slate-600 text-[10px] font-medium rounded">
                            {tech}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Confidence Assessment & Decision Card */}
          <ConfidenceDecisionCard assessment={proposalData?.confidence_assessment} />

          {/* Proposal Editor Card */}
          <div className="card space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                Full Cover Letter (Editable)
              </span>
              <button
                onClick={handleCopy}
                className="btn-primary py-2 px-4 text-xs font-bold shadow-sm"
              >
                {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                <span>{copied ? 'Copied to Clipboard!' : 'Copy Proposal for Upwork'}</span>
              </button>
            </div>

            <textarea
              rows={13}
              value={proposalText}
              onChange={(e) => setProposalText(e.target.value)}
              className="textarea text-sm leading-relaxed text-slate-800 bg-slate-50/50 border-slate-200 focus:bg-white font-sans"
            />

            {/* Screening Answers */}
            {proposalData.screening_answers && proposalData.screening_answers.length > 0 && (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3 mt-4">
                <div className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                  Answers to Client Questions ({proposalData.screening_answers.length})
                </div>

                <div className="space-y-3">
                  {proposalData.screening_answers.map((qa, i) => (
                    <div key={i} className="bg-white border border-slate-200 rounded-lg p-3 space-y-1">
                      <p className="text-xs font-bold text-slate-700">Q: {qa.question}</p>
                      <p className="text-xs text-slate-600 leading-relaxed border-l-2 border-orange-400 pl-2 mt-1">
                        {qa.answer}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex justify-end pt-2">
              <button
                onClick={handleCopy}
                className="btn-primary w-full sm:w-auto px-6 py-2.5 text-sm"
              >
                {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                <span>{copied ? 'Copied!' : 'Copy Full Proposal'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

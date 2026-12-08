import { useState, useEffect } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  FileText, Copy, Check, Sparkles, RefreshCw, Loader2,
  ArrowLeft, MessageSquareQuote, CheckCircle2, ChevronDown,
  Award, TrendingUp, ExternalLink, Briefcase, Zap, HelpCircle,
  Shield, Building2, Target, AlertTriangle, XCircle, Send, CheckSquare,
  MessageSquare
} from 'lucide-react'
import { getProfiles, generateProposal, generateProposalStrategy } from '../services/api'
import DecisionCard from '../components/features/DecisionCard'
import toast from 'react-hot-toast'

// Alias for backwards compatibility
const ConfidenceDecisionCard = DecisionCard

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
    id: 'enterprise',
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
  const [loadingStrategy, setLoadingStrategy] = useState(false)
  const [strategyData, setStrategyData] = useState(null)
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

  // Automatically trigger proposal & strategy generation if state came from Match page
  useEffect(() => {
    if (location.state?.selectedProfile?.id && location.state?.job?.description) {
      handleFetchStrategy(
        location.state.selectedProfile.id,
        location.state.job.title || '',
        location.state.job.description || ''
      )
      handleGenerate(
        location.state.selectedProfile.id,
        'problem_solution',
        location.state.job.title || '',
        location.state.job.description || ''
      )
    }
  }, [location.state])

  const handleFetchStrategy = async (targetProfileId, overrideTitle, overrideDesc) => {
    const profId = targetProfileId || selectedProfileId
    const titleVal = overrideTitle !== undefined ? overrideTitle : jobTitle
    const descVal = overrideDesc !== undefined ? overrideDesc : jobDescription
    if (!profId || !titleVal.trim() || !descVal.trim()) {
      toast.error('Please select a freelancer and enter job title and description.')
      return
    }
    setLoadingStrategy(true)
    try {
      const skillsList = location.state?.job?.requiredSkills || location.state?.job?.skills
      const skillsArray = Array.isArray(skillsList)
        ? skillsList
        : (typeof skillsList === 'string' && skillsList.trim()
            ? skillsList.split(',').map(s => s.trim()).filter(Boolean)
            : [])
      const { data } = await generateProposalStrategy({
        profile_id: profId,
        job_title: titleVal,
        job_description: descVal,
        required_skills: skillsArray,
        budget_or_rate: location.state?.job?.budget || null,
        deadline: location.state?.job?.deadline || null,
      })
      setStrategyData(data)
      if (data?.recommended_format) {
        setProposalFormat(data.recommended_format)
      }
    } catch {
      toast.error('Could not load proposal strategy.')
    } finally {
      setLoadingStrategy(false)
    }
  }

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
              const isRecommended = strategyData?.recommended_format === fmt.id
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
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${isRecommended ? 'bg-orange-500 text-white' : fmt.tagClass}`}>
                        {isRecommended ? 'Recommended' : fmt.tag}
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

        {/* Action buttons */}
        <div className="pt-2 flex flex-col sm:flex-row sm:items-center justify-end gap-3">
          <button
            type="button"
            onClick={() => handleFetchStrategy(selectedProfileId)}
            disabled={loadingStrategy}
            className="btn-secondary w-full sm:w-auto px-5 py-3 text-sm font-semibold"
          >
            {loadingStrategy ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Analyzing Strategy...</span>
              </>
            ) : (
              <>
                <Target className="w-4 h-4 text-orange-500" />
                <span>Get Proposal Strategy</span>
              </>
            )}
          </button>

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

      {/* AI Fallback Warning Banner */}
      {(proposalData?.ai_fallback || strategyData?.ai_fallback) && (
        <div className="flex items-start gap-2.5 bg-amber-50 border border-amber-300 text-amber-900 rounded-xl p-3.5 text-xs">
          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <p className="font-bold">AI generation failed: showing template draft</p>
            {(proposalData?.ai_error || strategyData?.ai_error) && (
              <p className="text-amber-800 mt-0.5">{proposalData?.ai_error || strategyData?.ai_error}</p>
            )}
          </div>
        </div>
      )}

      {/* Proposal Strategy Recommendations */}
      {strategyData && (
        <div className="card space-y-4 border-orange-200 bg-orange-50/30">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-orange-100">
            <div className="flex items-center gap-2">
              <Target className="w-5 h-5 text-orange-500" />
              <div>
                <h2 className="text-base font-bold text-slate-900">Proposal Strategy Recommendations</h2>
                <p className="text-xs text-slate-500">
                  Match Score: <strong className="text-slate-800">{Math.round(strategyData.match_score)}/100</strong> ({strategyData.recommendation})
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setProposalFormat(strategyData.recommended_format)}
              className="btn-secondary text-xs py-1.5 px-3 border-orange-300 text-orange-800 hover:bg-orange-100"
            >
              Use Recommended: {PROPOSAL_FORMATS.find(f => f.id === strategyData.recommended_format)?.label || strategyData.recommended_format}
            </button>
          </div>

          <p className="text-xs text-slate-700 bg-white border border-orange-100 rounded-xl p-3">
            <strong className="text-orange-700">Why this format:</strong> {strategyData.format_reason}
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="bg-white border border-slate-200 rounded-xl p-3 space-y-1.5">
              <h3 className="font-bold text-slate-800">Key Highlights</h3>
              <ul className="space-y-1 text-slate-600 list-disc pl-4">
                {strategyData.key_highlights?.map((h, i) => <li key={i}>{h}</li>)}
              </ul>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-3 space-y-1.5">
              <h3 className="font-bold text-slate-800">Freelancer Strengths</h3>
              <ul className="space-y-1 text-slate-600 list-disc pl-4">
                {strategyData.freelancer_strengths?.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-3 space-y-1.5">
              <h3 className="font-bold text-slate-800">Relevant Portfolio</h3>
              {strategyData.relevant_portfolio_projects?.length > 0 ? (
                <ul className="space-y-1 text-slate-600 list-disc pl-4">
                  {strategyData.relevant_portfolio_projects.map((p, i) => (
                    <li key={i}><strong>{p.title}</strong> ({Math.round(p.score)}% fit)</li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-400 italic">No linked portfolio projects matched.</p>
              )}
            </div>
          </div>

          {strategyData.gaps_to_address?.length > 0 && (
            <div className="bg-amber-50/70 border border-amber-200 rounded-xl p-3 text-xs space-y-1.5">
              <h3 className="font-bold text-amber-900">Gaps to Address</h3>
              <ul className="space-y-1 text-amber-900 list-disc pl-4">
                {strategyData.gaps_to_address.map((g, i) => <li key={i}>{g}</li>)}
              </ul>
            </div>
          )}

          <div className="bg-white border border-slate-200 rounded-xl p-3 text-xs space-y-1.5">
            <h3 className="font-bold text-slate-800">Recommended Approach</h3>
            <ol className="space-y-1 text-slate-700 list-decimal pl-4">
              {strategyData.recommended_approach?.map((step, i) => <li key={i}>{step}</li>)}
            </ol>
          </div>
        </div>
      )}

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
                          <span className="font-bold text-slate-900 text-sm">{(proj.title || '').replace(/\bcopy\s+title\b/gi, '').trim()}</span>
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

          {/* Proposal Assessment & Decision Card */}
          <DecisionCard assessment={proposalData?.assessment || proposalData?.confidence_assessment} />

          {/* Proposal Editor Card */}
          <div className="card space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                Full Cover Letter (Editable)
              </span>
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
                    <div key={i} className="bg-white border border-slate-200 rounded-lg p-3 space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-xs font-bold text-slate-700">Q: {qa.question}</p>
                        <button
                          type="button"
                          onClick={() => {
                            navigator.clipboard.writeText(qa.answer)
                            toast.success(`Copied answer to Question ${i + 1}!`)
                          }}
                          className="text-[11px] font-semibold text-slate-500 hover:text-slate-800 flex items-center gap-1 shrink-0 px-2 py-0.5 rounded hover:bg-slate-100 transition-colors"
                        >
                          <Copy className="w-3 h-3" />
                          <span>Copy Answer</span>
                        </button>
                      </div>
                      <p className="text-xs text-slate-600 leading-relaxed border-l-2 border-orange-400 pl-2">
                        {qa.answer}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
              <button
                type="button"
                onClick={() =>
                  navigate('/followup', {
                    state: {
                      profileId: selectedProfileId,
                      jobTitle,
                      jobDescription,
                      proposal: proposalText,
                    },
                  })
                }
                className="btn-secondary w-full sm:w-auto px-5 py-2.5 text-sm font-semibold border-purple-200 text-purple-700 hover:bg-purple-50 hover:border-purple-300"
              >
                <MessageSquare className="w-4 h-4" />
                <span>Generate Follow-Up Messages (48h &amp; 5d)</span>
              </button>

              <button
                onClick={handleCopy}
                className={`w-full sm:w-auto px-6 py-2.5 text-sm ${proposalData?.ai_fallback ? 'btn-secondary border-amber-300 text-amber-800 hover:bg-amber-50' : 'btn-primary'}`}
              >
                {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                <span>
                  {copied
                    ? 'Copied!'
                    : proposalData?.ai_fallback
                      ? 'Do not send: draft from template'
                      : 'Copy Full Proposal'}
                </span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Search, Sparkles, Star, MapPin, ArrowRight,
  Loader2, CheckCircle2, UserCheck, Briefcase,
  TrendingUp, AlertTriangle, XCircle, ChevronDown, ChevronUp,
  DollarSign, Calendar, Award, BarChart2, Target, Zap, Check, HelpCircle,
  User, ExternalLink, X, ShieldCheck, Globe
} from 'lucide-react'
import { matchProfiles, evaluateJob } from '../services/api'
import toast from 'react-hot-toast'

const QUICK_SAMPLES = [
  {
    tag: 'AI & Automation Specialist',
    title: 'Looking for n8n and Make.com automation specialist',
    description: 'We need an experienced developer to automate our client onboarding and lead generation pipelines. You will build workflows in n8n and Make.com, integrate AI models for data parsing, and connect our CRM APIs.',
    skills: 'n8n, Make.com, Python, API Integrations',
    budget: '$30 - $50 / hr'
  },
  {
    tag: 'Python & FastAPI Developer',
    title: 'Senior Python Developer for AI & Vector Search App',
    description: 'Looking for a senior Python engineer to build backend APIs with FastAPI and Supabase pgvector. Experience with embeddings, LLMs, and PostgreSQL database design is required.',
    skills: 'Python, FastAPI, Supabase, PostgreSQL',
    budget: '$50 - $80 / hr'
  }
]

// ── Recommendation badge ──────────────────────────────────────────────────────
function RecommendationBadge({ rec }) {
  const cfg = {
    Apply:  { bg: 'bg-green-100',  text: 'text-green-800',  border: 'border-green-300',  icon: CheckCircle2,   label: '✅ Apply' },
    Review: { bg: 'bg-amber-100',  text: 'text-amber-800',  border: 'border-amber-300',  icon: AlertTriangle,  label: '⚠️ Review' },
    Skip:   { bg: 'bg-red-100',    text: 'text-red-700',    border: 'border-red-300',    icon: XCircle,        label: '🚫 Skip' },
  }
  const c = cfg[rec] || cfg.Review
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-bold border ${c.bg} ${c.text} ${c.border}`}>
      {c.label}
    </span>
  )
}

// ── Score ring ────────────────────────────────────────────────────────────────
function ScoreRing({ score, size = 72 }) {
  const r = (size / 2) - 6
  const circumference = 2 * Math.PI * r
  const filled = (score / 100) * circumference
  const color = score >= 80 ? '#16a34a' : score >= 60 ? '#d97706' : '#dc2626'
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="shrink-0">
      <circle cx={size/2} cy={size/2} r={r} fill="none" stroke="#e2e8f0" strokeWidth="6" />
      <circle
        cx={size/2} cy={size/2} r={r} fill="none"
        stroke={color} strokeWidth="6"
        strokeDasharray={`${filled} ${circumference}`}
        strokeLinecap="round"
        transform={`rotate(-90 ${size/2} ${size/2})`}
      />
      <text x="50%" y="50%" dominantBaseline="middle" textAnchor="middle"
        fontSize="13" fontWeight="800" fill={color}>
        {Math.round(score)}
      </text>
    </svg>
  )
}

// ── Criterion bar ─────────────────────────────────────────────────────────────
function CriterionBar({ name, score, weight, included = true, note }) {
  const pct = Math.round(score)
  const color = pct >= 80 ? 'bg-green-500' : pct >= 60 ? 'bg-amber-400' : 'bg-red-400'
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs font-medium text-slate-700">
        <span className="flex items-center gap-1">
          {name}
          {!included && <span className="text-[10px] text-slate-400 italic">(omitted)</span>}
        </span>
        <span className="text-slate-500">
          {included ? (
            <>{(weight * 100).toFixed(1)}% weight · <strong className="text-slate-800">{pct}pts</strong></>
          ) : (
            <span className="text-slate-400">0% (redistributed)</span>
          )}
        </span>
      </div>
      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${included ? color : 'bg-slate-300'}`}
          style={{ width: `${included ? pct : 0}%` }}
        />
      </div>
      {note && <p className="text-[10px] text-slate-400 italic pt-0.5">{note}</p>}
    </div>
  )
}

// ── Skill chip ────────────────────────────────────────────────────────────────
function SkillChip({ skill, matched }) {
  return (
    <span className={`px-2.5 py-0.5 rounded-lg text-xs font-medium border ${
      matched
        ? 'bg-green-50 text-green-800 border-green-200'
        : 'bg-red-50 text-red-700 border-red-200'
    }`}>
      {matched ? '✓' : '✗'} {skill}
    </span>
  )
}

// ── Evaluation panel modal ───────────────────────────────────────────────────
function EvaluationPanel({ evaluation, onClose }) {
  const [showPortfolio, setShowPortfolio] = useState(false)
  const [showRequirementDetails, setShowRequirementDetails] = useState(false)
  const e = evaluation

  const recColor = {
    Apply:  'border-green-400 bg-green-50',
    Review: 'border-amber-400 bg-amber-50',
    Skip:   'border-red-400 bg-red-50',
  }[e.recommendation] || 'border-slate-200 bg-white'

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div
        className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto"
        onClick={ev => ev.stopPropagation()}
      >
        {/* Header */}
        <div className={`p-6 border-b-2 ${recColor} rounded-t-2xl`}>
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-lg font-extrabold text-slate-900">Suitability Report</h2>
                <RecommendationBadge rec={e.recommendation} />
              </div>
              <p className="text-sm text-slate-600">
                <span className="font-semibold">{e.profile_name}</span> · {e.job_title}
              </p>
            </div>
            <ScoreRing score={e.final_score} size={76} />
          </div>
          <p className="text-sm text-slate-700 mt-3 leading-relaxed">{e.explanation}</p>
          {e.override_reasons?.length > 0 && (
            <div className="mt-3 space-y-1">
              {e.override_reasons.map((r, i) => (
                <div key={i} className="flex items-start gap-2 text-xs text-amber-800 bg-amber-100 border border-amber-300 rounded-lg px-3 py-2">
                  <AlertTriangle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                  {r}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="p-6 space-y-6">
          {/* Criterion Scores */}
          <section>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-800 flex items-center gap-1.5">
                <BarChart2 className="w-4 h-4 text-orange-500" /> Evaluation Criteria
              </h3>
              {!e.has_deadline && (
                <span className="text-[11px] font-medium text-orange-600 bg-orange-50 border border-orange-200 px-2 py-0.5 rounded-full">
                  Timeline weight redistributed
                </span>
              )}
            </div>
            <div className="space-y-3">
              {e.criterion_details?.map(c => (
                <CriterionBar
                  key={c.name}
                  name={c.name}
                  score={c.score}
                  weight={c.weight}
                  included={c.included}
                  note={c.note}
                />
              ))}
            </div>
          </section>

          {/* Granular Requirement Breakdown (Strengths / Partial / Gaps) */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-800 flex items-center gap-1.5">
                <Target className="w-4 h-4 text-orange-500" /> Requirement Shopping List Fit
              </h3>
              {e.requirement_matches?.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowRequirementDetails(v => !v)}
                  className="text-xs font-semibold text-orange-600 hover:text-orange-700 underline underline-offset-2"
                >
                  {showRequirementDetails ? 'Hide Sentences' : 'Inspect Matched Proof'}
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {/* Strengths */}
              <div className="p-3 bg-green-50/70 border border-green-200 rounded-xl space-y-1.5">
                <div className="flex items-center justify-between text-xs font-bold text-green-900">
                  <span className="flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5 text-green-600" /> Strengths (≥50%)</span>
                  <span className="px-1.5 py-0.2 bg-green-200 rounded-full text-[10px]">{e.experience_strengths?.length || 0}</span>
                </div>
                {e.experience_strengths?.length > 0 ? (
                  <ul className="space-y-1 text-[11px] text-green-800">
                    {e.experience_strengths.map((s, i) => (
                      <li key={i} className="line-clamp-2">• {s}</li>
                    ))}
                  </ul>
                ) : <p className="text-[11px] text-slate-400 italic">None</p>}
              </div>

              {/* Partial */}
              <div className="p-3 bg-amber-50/70 border border-amber-200 rounded-xl space-y-1.5">
                <div className="flex items-center justify-between text-xs font-bold text-amber-900">
                  <span className="flex items-center gap-1"><HelpCircle className="w-3.5 h-3.5 text-amber-600" /> Partial (40–50%)</span>
                  <span className="px-1.5 py-0.2 bg-amber-200 rounded-full text-[10px]">{e.experience_partial?.length || 0}</span>
                </div>
                {e.experience_partial?.length > 0 ? (
                  <ul className="space-y-1 text-[11px] text-amber-800">
                    {e.experience_partial.map((s, i) => (
                      <li key={i} className="line-clamp-2">• {s}</li>
                    ))}
                  </ul>
                ) : <p className="text-[11px] text-slate-400 italic">None</p>}
              </div>

              {/* Gaps */}
              <div className="p-3 bg-red-50/70 border border-red-200 rounded-xl space-y-1.5">
                <div className="flex items-center justify-between text-xs font-bold text-red-900">
                  <span className="flex items-center gap-1"><XCircle className="w-3.5 h-3.5 text-red-600" /> Gaps (&lt;40%)</span>
                  <span className="px-1.5 py-0.2 bg-red-200 rounded-full text-[10px]">{e.experience_gaps?.length || 0}</span>
                </div>
                {e.experience_gaps?.length > 0 ? (
                  <ul className="space-y-1 text-[11px] text-red-800">
                    {e.experience_gaps.map((s, i) => (
                      <li key={i} className="line-clamp-2">• {s}</li>
                    ))}
                  </ul>
                ) : <p className="text-[11px] text-slate-400 italic">None</p>}
              </div>
            </div>

            {/* Inspect Matched Proof Drawer */}
            {showRequirementDetails && e.requirement_matches?.length > 0 && (
              <div className="mt-3 p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-2 text-xs max-h-60 overflow-y-auto">
                <p className="font-bold text-slate-700 text-[11px]">Exact Matched Proof per Requirement:</p>
                {e.requirement_matches.map((m, idx) => (
                  <div key={idx} className="p-2.5 bg-white border border-slate-200 rounded-lg space-y-1">
                    <div className="flex items-center justify-between font-semibold">
                      <span className="text-slate-900 font-bold">{m.requirement}</span>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        m.classification === 'Strength' ? 'bg-green-100 text-green-800' :
                        m.classification === 'Partial'  ? 'bg-amber-100 text-amber-800' :
                                                          'bg-red-100 text-red-800'
                      }`}>
                        {m.classification} ({Math.round(m.similarity * 100)}%)
                      </span>
                    </div>
                    {m.matched_sentence && (
                      <p className="text-slate-600 text-[11px] pl-2 border-l-2 border-orange-400">
                        <span className="text-slate-400 uppercase text-[9px] font-bold mr-1">[{m.source || 'Proof'}]:</span>
                        "{m.matched_sentence}"
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Core Skills Tag Matrix */}
          <section>
            <h3 className="text-sm font-bold text-slate-800 mb-3 flex items-center gap-1.5">
              <Zap className="w-4 h-4 text-orange-500" /> Core Skills Alignment
            </h3>
            {(e.matched_skills?.length > 0 || e.missing_skills?.length > 0) ? (
              <div className="flex flex-wrap gap-1.5">
                {e.matched_skills?.map(s => <SkillChip key={s} skill={s} matched />)}
                {e.missing_skills?.map(s => <SkillChip key={s} skill={s} matched={false} />)}
              </div>
            ) : (
              <p className="text-xs text-slate-500">No explicit skills to compare.</p>
            )}
          </section>

          {/* Portfolio Projects (Evaluated Per Project) */}
          {e.top_portfolio_projects?.length > 0 && (
            <section>
              <button
                type="button"
                onClick={() => setShowPortfolio(v => !v)}
                className="w-full flex items-center justify-between text-sm font-bold text-slate-800 mb-1"
              >
                <span className="flex items-center gap-1.5">
                  <Briefcase className="w-4 h-4 text-orange-500" />
                  Portfolio Projects — Evaluated Per Project ({e.top_portfolio_projects.length})
                </span>
                {showPortfolio ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>
              {showPortfolio && (
                <div className="space-y-2 mt-2">
                  {e.top_portfolio_projects.map((p, i) => (
                    <div key={p.id || i} className="bg-orange-50 border border-orange-200 rounded-xl p-3 text-xs space-y-1">
                      <div className="flex items-center gap-2 font-bold text-orange-900">
                        <span className="w-5 h-5 rounded-full bg-orange-500 text-white flex items-center justify-center text-[10px]">{i + 1}</span>
                        {p.title}
                        <span className="ml-auto text-orange-600 font-semibold">{Math.round(p.score || p.similarity_pct)}% requirement fit</span>
                      </div>
                      {p.role && <p className="text-purple-700 font-semibold pl-7">{p.role}</p>}
                      <p className="text-slate-600 pl-7 leading-relaxed line-clamp-2">
                        {p.project_description || p.project_overview}
                      </p>
                      {p.skills?.length > 0 && (
                        <div className="pl-7 flex flex-wrap gap-1 pt-1">
                          {p.skills.slice(0, 5).map(s => (
                            <span key={s} className="px-2 py-0.5 bg-white border border-orange-200 rounded text-orange-700 text-[10px] font-medium">{s}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {/* Budget */}
          <section>
            <h3 className="text-xs font-bold text-slate-700 mb-2 flex items-center gap-1">
              <DollarSign className="w-3.5 h-3.5 text-orange-500" /> Budget Compatibility
            </h3>
            <div className={`text-xs rounded-xl p-3 border ${
              e.budget?.compatible === true  ? 'bg-green-50 border-green-200 text-green-800' :
              e.budget?.compatible === false ? 'bg-red-50 border-red-200 text-red-700' :
                                               'bg-slate-50 border-slate-200 text-slate-600'
            }`}>
              <div className="flex justify-between font-semibold mb-1">
                <span>{e.budget?.compatible === true ? '✓ Compatible' : e.budget?.compatible === false ? '✗ Incompatible' : '— Neutral'}</span>
                <span className="font-bold">Score: {Math.round(e.criterion_scores?.budget_compatibility ?? 50)}/100</span>
              </div>
              <p className="leading-relaxed">{e.budget?.note}</p>
            </div>
          </section>

          {/* Timeline */}
          <section>
            <h3 className="text-xs font-bold text-slate-700 mb-2 flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5 text-orange-500" /> Timeline Compatibility
            </h3>
            <div className={`text-xs rounded-xl p-3 border ${
              !e.has_deadline               ? 'bg-slate-50 border-slate-200 text-slate-600' :
              e.timeline?.compatible === true  ? 'bg-green-50 border-green-200 text-green-800' :
              e.timeline?.compatible === false ? 'bg-red-50 border-red-200 text-red-700' :
                                                 'bg-slate-50 border-slate-200 text-slate-600'
            }`}>
              <div className="flex justify-between font-semibold mb-1">
                <span>
                  {!e.has_deadline ? '— No Deadline Provided' : (e.timeline?.compatible === true ? '✓ Feasible' : '✗ Problematic')}
                </span>
                <span className="font-bold">
                  {!e.has_deadline ? 'Weight Redistributed' : `Score: ${Math.round(e.criterion_scores?.timeline_compatibility ?? 0)}/100`}
                </span>
              </div>
              <p className="leading-relaxed">{e.timeline?.note}</p>
            </div>
          </section>
        </div>

        {/* Footer */}
        <div className="px-6 pb-5 flex justify-end">
          <button onClick={onClose} className="btn-primary py-2 px-5 text-sm">
            Close
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Profile Detail Modal ─────────────────────────────────────────────────────
function ProfileModal({ profile, onClose, onProceedToProposal }) {
  if (!profile) return null

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div
        className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto"
        onClick={(ev) => ev.stopPropagation()}
      >
        {/* Header */}
        <div className="p-6 border-b border-slate-100 bg-slate-50/70 rounded-t-2xl flex items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="w-14 h-14 rounded-full bg-orange-100 text-orange-600 font-extrabold flex items-center justify-center text-xl shrink-0 shadow-xs">
              {profile.name?.charAt(0) || 'U'}
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-xl font-bold text-slate-900">{profile.name}</h2>
                {profile.agency && (
                  <span className="text-xs font-semibold text-orange-600 bg-orange-50 border border-orange-200 px-2.5 py-0.5 rounded-md">
                    {profile.agency}
                  </span>
                )}
                {profile.job_success_score && (
                  <span className="text-xs font-bold text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded-md flex items-center gap-1">
                    <ShieldCheck className="w-3.5 h-3.5" />
                    {profile.job_success_score}
                  </span>
                )}
              </div>
              <p className="text-xs sm:text-sm font-medium text-slate-600">{profile.title}</p>
              <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 pt-1">
                {profile.hourly_rate > 0 && (
                  <span className="font-bold text-slate-800 bg-slate-100 px-2 py-0.5 rounded">
                    ${profile.hourly_rate}/hr
                  </span>
                )}
                {profile.location && (
                  <span className="flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-slate-400" />
                    {profile.location}
                  </span>
                )}
              </div>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6 text-sm text-slate-700">
          {/* Bio */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Professional Overview</h3>
            <p className="leading-relaxed text-slate-600 whitespace-pre-line text-xs sm:text-sm">
              {profile.bio || 'No bio provided.'}
            </p>
          </section>

          {/* Skills */}
          {profile.skills && profile.skills.length > 0 && (
            <section className="space-y-2">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Skills & Deliverables</h3>
              <div className="flex flex-wrap gap-1.5">
                {profile.skills.map((s) => (
                  <span key={s} className="px-2.5 py-1 rounded-lg text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200">
                    {s}
                  </span>
                ))}
              </div>
            </section>
          )}

          {/* Work History / Experience Summary */}
          {profile.experience_summary && (
            <section className="space-y-2">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Experience Summary</h3>
              <p className="text-xs sm:text-sm text-slate-600 leading-relaxed bg-slate-50 p-3 rounded-xl border border-slate-100">
                {profile.experience_summary}
              </p>
            </section>
          )}

          {/* Languages & Working Style */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {profile.languages && profile.languages.length > 0 && (
              <div className="space-y-1.5">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Languages</h3>
                <ul className="text-xs space-y-1 text-slate-600">
                  {profile.languages.map((l, idx) => (
                    <li key={idx} className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-slate-400" />
                      {l}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {profile.working_style && profile.working_style.length > 0 && (
              <div className="space-y-1.5">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Working Style</h3>
                <div className="flex flex-wrap gap-1">
                  {profile.working_style.map((ws, idx) => (
                    <span key={idx} className="px-2 py-0.5 rounded text-[11px] bg-slate-100 text-slate-600">
                      {ws}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 bg-slate-50 border-t border-slate-100 rounded-b-2xl flex items-center justify-between">
          <button onClick={onClose} className="btn-secondary py-2 px-4 text-xs font-medium">
            Close
          </button>
          <button
            onClick={() => {
              onClose()
              if (onProceedToProposal) onProceedToProposal(profile)
            }}
            className="btn-primary py-2 px-4 text-xs font-bold flex items-center gap-1.5"
          >
            <span>Write Proposal as {profile.name?.split(' ')[0]}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Main Matcher Page ─────────────────────────────────────────────────────────
export default function MatcherPage() {
  const navigate = useNavigate()

  const [jobTitle, setJobTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [requiredSkills, setRequiredSkills] = useState('')
  const [budgetType, setBudgetType] = useState('hourly')
  const [budgetMin, setBudgetMin] = useState('')
  const [budgetMax, setBudgetMax] = useState('')
  const [deadline, setDeadline] = useState('')

  const formatBudget = () => {
    const min = budgetMin.trim()
    const max = budgetMax.trim()
    if (!min && !max) return ''
    const suffix = budgetType === 'hourly' ? '/hr' : ' fixed'
    if (min && max) return `$${min} - $${max}${suffix}`
    return `$${min || max}${suffix}`
  }
  const budget = formatBudget()

  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)

  // Evaluation state
  const [evaluating, setEvaluating] = useState(null)   // profileId being evaluated
  const [evaluationResult, setEvaluationResult] = useState(null)
  const [viewingProfile, setViewingProfile] = useState(null)

  const handleApplySample = (sample) => {
    setJobTitle(sample.title)
    setJobDescription(sample.description)
    setRequiredSkills(sample.skills)
    const nums = (sample.budget || '').match(/\d+/g) || []
    setBudgetType((sample.budget || '').toLowerCase().includes('fixed') ? 'fixed' : 'hourly')
    setBudgetMin(nums[0] || '')
    setBudgetMax(nums[1] || '')
    toast.success(`Loaded "${sample.tag}"`)
  }

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!jobTitle.trim() || !jobDescription.trim()) {
      return
    }

    setLoading(true)
    setResults(null)

    try {
      const skillsArray = requiredSkills
        ? requiredSkills.split(',').map((s) => s.trim()).filter(Boolean)
        : []

      const { data } = await matchProfiles({
        job_title: jobTitle,
        job_description: jobDescription,
        required_skills: skillsArray,
        budget_or_rate: budget || null,
        deadline: deadline || null,
        match_count: 5,
      })

      setResults(data.matches || [])
      toast.success(`Found ${data.matches?.length || 0} matching freelancer(s)!`)
    } catch (err) {
      toast.error('Could not match profiles. Make sure backend is running.')
    } finally {
      setLoading(false)
    }
  }

  const handleProceedToProposal = (profile, topProject) => {
    navigate('/proposal', {
      state: {
        selectedProfile: profile,
        topProject: topProject,
        job: {
          title: jobTitle,
          description: jobDescription,
          skills: requiredSkills,
          budget: budget,
          deadline: deadline,
          requiredSkills: requiredSkills,
        }
      }
    })
  }

  const handleEvaluate = async (profileId) => {
    if (!jobTitle.trim() || !jobDescription.trim()) {
      toast.error('Job title and description are required for evaluation')
      return
    }
    setEvaluating(profileId)
    try {
      const skillsArray = requiredSkills
        ? requiredSkills.split(',').map(s => s.trim()).filter(Boolean)
        : []

      const { data } = await evaluateJob({
        profile_id: profileId,
        job_title: jobTitle,
        job_description: jobDescription,
        required_skills: skillsArray,
        optional_skills: [],
        budget_or_rate: budget || null,
        deadline: deadline || null,
        portfolio_match_count: 5,
      })
      setEvaluationResult(data)
    } catch (err) {
      toast.error('Evaluation failed. Make sure the backend is running.')
    } finally {
      setEvaluating(null)
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Title */}
      <div className="space-y-1">
        <h1 className="page-title text-xl sm:text-2xl">Find the Best Freelancer for this Job</h1>
        <p className="page-subtitle text-xs sm:text-sm">
          Unified scoring comparing requirements sentence-by-sentence. Card scores and Suitability Report scores are 100% identical.
        </p>
      </div>

      {/* Quick Samples */}
      <div className="flex items-center gap-2 flex-wrap text-xs">
        <span className="text-slate-400 font-medium">Try a sample:</span>
        {QUICK_SAMPLES.map((sample, i) => (
          <button
            key={i}
            type="button"
            onClick={() => handleApplySample(sample)}
            className="px-3 py-1 rounded-full bg-white border border-slate-200 text-slate-700 hover:border-orange-400 hover:text-orange-600 font-medium transition-all shadow-xs"
          >
            {sample.tag}
          </button>
        ))}
      </div>

      {/* Main Job Input Card */}
      <form onSubmit={handleSearch} className="card space-y-4">
        <div>
          <label className="label">Job Title *</label>
          <input
            className="input"
            placeholder="e.g. AI Automation Specialist needed for n8n & Make"
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
          />
        </div>

        <div>
          <label className="label">Job Description *</label>
          <textarea
            className="textarea"
            rows={6}
            placeholder="Paste the full job posting from Upwork here..."
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Key Skills (Optional)</label>
            <input
              className="input"
              placeholder="e.g. n8n, Make.com, Python, FastAPI"
              value={requiredSkills}
              onChange={(e) => setRequiredSkills(e.target.value)}
            />
            <p className="helper-text">Separate skills with commas</p>
          </div>
          <div>
            <label className="label">Client Budget / Rate (Optional)</label>
            <div className="grid grid-cols-3 gap-2">
              <select
                className="input text-xs"
                value={budgetType}
                onChange={(e) => setBudgetType(e.target.value)}
              >
                <option value="hourly">Hourly</option>
                <option value="fixed">Fixed</option>
              </select>
              <input
                type="number"
                min="0"
                className="input text-xs"
                placeholder="Min ($)"
                value={budgetMin}
                onChange={(e) => setBudgetMin(e.target.value)}
              />
              <input
                type="number"
                min="0"
                className="input text-xs"
                placeholder="Max ($)"
                value={budgetMax}
                onChange={(e) => setBudgetMax(e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Deadline row */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Project Deadline / Timeline (Optional)</label>
            <input
              className="input"
              placeholder="e.g. 2 weeks, ASAP, flexible (leave empty if none)"
              value={deadline}
              onChange={(e) => setDeadline(e.target.value)}
            />
            <p className="helper-text">If omitted, timeline weight (10%) is automatically redistributed across the other 4 criteria.</p>
          </div>
        </div>

        <div className="pt-2 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full sm:w-auto px-8 py-3 text-base"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>Evaluating Team Members...</span>
              </>
            ) : (
              <>
                <Search className="w-5 h-5" />
                <span>Find Matching Freelancers</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Results Section */}
      {results && (
        <div className="space-y-4 pt-2">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">Best Matching Team Members ({results.length})</h2>
            <span className="text-xs text-slate-500">
              Ranked by unified suitability score
            </span>
          </div>

          {results.length === 0 ? (
            <div className="card text-center py-12 text-slate-500">
              <p className="font-semibold text-slate-700">No matching profiles found</p>
              <p className="text-xs text-slate-400 mt-1">Try adding more freelancer profiles in the "Freelancers" tab.</p>
            </div>
          ) : (
            <div className="space-y-4">
              {results.map((match, idx) => {
                const p = match.profile
                const score = Math.round(match.similarity_percentage)
                const isEvaluating = evaluating === p.id
                return (
                  <div key={p.id} className="card-hover flex flex-col md:flex-row md:items-start justify-between gap-5 p-6">
                    <div className="space-y-2 flex-1">
                      <div className="flex items-center gap-3">
                        <div className="w-11 h-11 rounded-full bg-orange-100 text-orange-600 font-bold flex items-center justify-center text-sm">
                          {p.name.charAt(0)}
                        </div>
                        <div>
                          <div className="flex items-center gap-2 flex-wrap">
                            <h3 className="font-bold text-slate-900 text-base">{p.name}</h3>
                            {idx === 0 && (
                              <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-green-100 text-green-800">
                                Best Match
                              </span>
                            )}
                            {p.agency && (
                              <span className="text-xs font-semibold text-orange-600 bg-orange-50 px-2 py-0.5 rounded-md">
                                {p.agency}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-500 mt-0.5 font-medium">{p.title}</p>
                        </div>
                      </div>

                      {/* Details row */}
                      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
                        {p.hourly_rate > 0 && (
                          <span className="font-semibold text-slate-800">
                            ${p.hourly_rate}/hr
                          </span>
                        )}
                        {p.location && (
                          <span className="flex items-center gap-1">
                            <MapPin className="w-3.5 h-3.5 text-slate-400" />
                            {p.location}
                          </span>
                        )}
                        {p.job_success_score && (
                          <span className="text-green-600 font-semibold">
                            {p.job_success_score}
                          </span>
                        )}
                      </div>

                      {/* Top Matching Case Study Proof */}
                      {match.top_project && (
                        <div className="bg-orange-50/80 border border-orange-200/90 rounded-xl p-3 text-xs space-y-1">
                          <div className="flex items-center gap-1.5 font-bold text-orange-950">
                            <span className="w-2 h-2 rounded-full bg-orange-500" />
                            <span>Verified Project: {(match.top_project.title || '').replace(/\bcopy\s+title\b/gi, '').trim()}</span>
                            {match.top_project.role && (
                              <span className="text-[10px] font-semibold text-purple-700 bg-purple-50 px-2 py-0.5 rounded border border-purple-200">
                                {match.top_project.role}
                              </span>
                            )}
                          </div>
                          <p className="text-slate-600 pl-3.5 leading-relaxed line-clamp-2">
                            {match.top_project.project_description || match.top_project.project_overview || match.top_project.measurable_outcome}
                          </p>
                        </div>
                      )}

                      {/* Matching Skills */}
                      {match.matched_skills && match.matched_skills.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 pt-1">
                          {match.matched_skills.map((skill) => (
                            <span key={skill} className="px-2.5 py-1 rounded-lg text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200">
                              ✓ {skill}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Right action block */}
                    <div className="flex items-center md:flex-col md:items-end justify-between md:justify-start gap-3 pt-3 md:pt-0 border-t md:border-t-0 border-slate-100 shrink-0 md:min-w-[140px]">
                      <div className="text-left md:text-right space-y-1">
                        <div className="text-2xl font-extrabold text-orange-600 leading-none">
                          {score}%
                        </div>
                        <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                          Profile Match
                        </div>
                        {match.portfolio_similarity !== undefined && match.portfolio_similarity !== null && (
                          <div className="inline-block px-2 py-0.5 rounded-full text-[11px] font-bold bg-green-100 text-green-800">
                            {Math.round(match.portfolio_similarity)}% Project Fit
                          </div>
                        )}
                      </div>

                      {/* View Profile Button */}
                      <button
                        onClick={() => setViewingProfile(p)}
                        className="btn-secondary py-2 px-4 text-xs font-semibold w-full md:w-auto flex items-center justify-center gap-1.5"
                        title="View freelancer full profile details"
                      >
                        <User className="w-3.5 h-3.5 text-slate-500" />
                        <span>View Profile</span>
                      </button>

                      {/* Evaluate Suitability Button */}
                      <button
                        onClick={() => handleEvaluate(p.id)}
                        disabled={isEvaluating}
                        className="btn-primary py-2 px-4 text-xs font-bold bg-orange-500 hover:bg-orange-600 w-full md:w-auto"
                        title="Open detailed requirement shopping list analysis"
                      >
                        {isEvaluating ? (
                          <><Loader2 className="w-3.5 h-3.5 animate-spin" /><span>Evaluating…</span></>
                        ) : (
                          <><Target className="w-3.5 h-3.5" /><span>Suitability Report</span></>
                        )}
                      </button>

                      <button
                        onClick={() => handleProceedToProposal(p, match.top_project)}
                        className="btn-primary py-2 px-4 text-xs font-bold w-full md:w-auto"
                      >
                        <span>Write Proposal</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* Evaluation Panel Modal */}
      {evaluationResult && (
        <EvaluationPanel
          evaluation={evaluationResult}
          onClose={() => setEvaluationResult(null)}
        />
      )}

      {/* View Profile Modal */}
      {viewingProfile && (
        <ProfileModal
          profile={viewingProfile}
          onClose={() => setViewingProfile(null)}
          onProceedToProposal={(p) => handleProceedToProposal(p, null)}
        />
      )}
    </div>
  )
}

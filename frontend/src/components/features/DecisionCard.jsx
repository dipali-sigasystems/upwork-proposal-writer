import React, { useState } from 'react'
import {
  Send, AlertTriangle, XCircle, Shield, Target,
  CheckCircle2, CheckSquare, ChevronDown, HelpCircle
} from 'lucide-react'

// ── Collapsible Section Helper ────────────────────────────────────────────────
function CollapsibleSection({ title, count, children, defaultOpen = true, headerClass = '', emptyMsg = null }) {
  const [open, setOpen] = useState(defaultOpen)
  if (count === 0 && emptyMsg === null) return null // Hide when empty and no message

  return (
    <div className="space-y-1.5">
      <button
        type="button"
        onClick={() => setOpen(prev => !prev)}
        className={`w-full flex items-center justify-between gap-1.5 text-xs font-bold ${headerClass} cursor-pointer select-none`}
      >
        <span className="flex items-center gap-1.5">
          {title} <span className="opacity-70">({count})</span>
        </span>
        <ChevronDown className={`w-3.5 h-3.5 transition-transform duration-200 ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        count > 0 ? (
          children
        ) : (
          <p className="text-xs opacity-60 italic pt-0.5">{emptyMsg}</p>
        )
      )}
    </div>
  )
}

/**
 * DecisionCard Component
 * Displays proposal assessment decision (Send / Send with Modifications / Do Not Send),
 * confidence badge (High/Medium/Low), fit score (/100), and collapsible lists for
 * Reasons, Potential Concerns (hidden if empty), and Suggested Modifications.
 */
export default function DecisionCard({ assessment }) {
  if (!assessment) return null

  const {
    confidence_level = 'Medium',
    decision = 'Send with Modifications',
    suitability_score,
    fit_score,
    reasons = [],
    concerns = [],
    suggested_modifications = [],
    modifications = [],
  } = assessment

  const mods = suggested_modifications.length > 0 ? suggested_modifications : modifications
  const displayScore = fit_score ?? suitability_score

  const decisionStyles = {
    'Send': {
      border: 'border-emerald-300',
      bg: 'bg-emerald-50/70',
      badgeBg: 'bg-emerald-100 text-emerald-800 border-emerald-300',
      icon: Send,
    },
    'Send with Modifications': {
      border: 'border-amber-300',
      bg: 'bg-amber-50/70',
      badgeBg: 'bg-amber-100 text-amber-800 border-amber-300',
      icon: AlertTriangle,
    },
    'Do Not Send': {
      border: 'border-red-300',
      bg: 'bg-red-50/70',
      badgeBg: 'bg-red-100 text-red-800 border-red-300',
      icon: XCircle,
    },
  }[decision] || {
    border: 'border-slate-300',
    bg: 'bg-slate-50',
    badgeBg: 'bg-slate-100 text-slate-800 border-slate-300',
    icon: HelpCircle,
  }

  const confidenceStyles = {
    'High': 'bg-emerald-100 text-emerald-800 border-emerald-300',
    'Medium': 'bg-amber-100 text-amber-800 border-amber-300',
    'Low': 'bg-red-100 text-red-800 border-red-300',
  }[confidence_level] || 'bg-slate-100 text-slate-800 border-slate-300'

  const DecisionIcon = decisionStyles.icon

  return (
    <div className={`rounded-2xl border-2 ${decisionStyles.border} ${decisionStyles.bg} p-5 shadow-sm space-y-4`}>
      {/* ── Header: Decision Badge + Confidence Pill + Fit Score ── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-200/80">
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold border shadow-xs ${decisionStyles.badgeBg}`}>
            <DecisionIcon className="w-3.5 h-3.5" />
            Decision: {decision}
          </span>
          <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold border ${confidenceStyles}`}>
            <Shield className="w-3 h-3" />
            {confidence_level} Confidence
          </span>
        </div>

        {displayScore !== undefined && displayScore !== null && (
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-600 bg-white/80 border border-slate-200 px-3 py-1 rounded-full shrink-0 shadow-2xs">
            <Target className="w-3.5 h-3.5 text-orange-500" />
            <span>Fit Score: <strong className="text-slate-900 font-extrabold">{Math.round(displayScore)}/100</strong></span>
          </div>
        )}
      </div>

      {/* ── Reasons & Concerns Grid ── */}
      <div className={`grid grid-cols-1 ${concerns.length > 0 ? 'md:grid-cols-2' : ''} gap-4`}>
        {/* Reasons Section — Collapsible */}
        <div className="bg-white/80 border border-emerald-200/80 rounded-xl p-3.5 shadow-2xs">
          <CollapsibleSection
            title={
              <>
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>Reasons &amp; Alignment</span>
              </>
            }
            count={reasons.length}
            headerClass="text-emerald-900"
            emptyMsg="No specific positive signals highlighted."
          >
            <ul className="space-y-1 text-xs text-slate-700 pt-1">
              {reasons.map((r, i) => (
                <li key={i} className="flex items-start gap-1.5">
                  <span className="text-emerald-500 font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{r}</span>
                </li>
              ))}
            </ul>
          </CollapsibleSection>
        </div>

        {/* Potential Concerns Section — HIDDEN when empty, Collapsible */}
        {concerns.length > 0 && (
          <div className="bg-white/80 border border-red-200/80 rounded-xl p-3.5 shadow-2xs">
            <CollapsibleSection
              title={
                <>
                  <AlertTriangle className="w-4 h-4 text-red-600 shrink-0" />
                  <span>Potential Concerns &amp; Gaps</span>
                </>
              }
              count={concerns.length}
              headerClass="text-red-900"
            >
              <ul className="space-y-1 text-xs text-slate-700 pt-1">
                {concerns.map((c, i) => (
                  <li key={i} className="flex items-start gap-1.5">
                    <span className="text-red-500 font-bold mt-0.5">•</span>
                    <span className="leading-relaxed">{c}</span>
                  </li>
                ))}
              </ul>
            </CollapsibleSection>
          </div>
        )}
      </div>

      {/* ── Suggested Modifications Section — Collapsible ── */}
      {mods.length > 0 && (
        <div className="bg-amber-50 border border-amber-300/90 rounded-xl p-3.5 shadow-2xs">
          <CollapsibleSection
            title={
              <>
                <CheckSquare className="w-4 h-4 text-amber-600 shrink-0" />
                <span>Suggested Modifications</span>
              </>
            }
            count={mods.length}
            headerClass="text-amber-900"
          >
            <ul className="space-y-1.5 text-xs text-amber-950 pt-1.5">
              {mods.map((mod, i) => (
                <li key={i} className="flex items-start gap-2 bg-white/70 border border-amber-200/80 rounded-lg p-2">
                  <span className="font-bold text-amber-700 text-xs shrink-0 mt-0.5">{i + 1}.</span>
                  <span className="leading-relaxed">{mod}</span>
                </li>
              ))}
            </ul>
          </CollapsibleSection>
        </div>
      )}
    </div>
  )
}

import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Users, Plus, Trash2, Loader2, RefreshCw, ChevronDown, ChevronUp, Sparkles,
  MapPin, Clock, Star, Award, Briefcase, FileText, ExternalLink, TrendingUp, X,
  Pencil, Search, Tag, Filter, CheckCircle2, Send, AlertCircle
} from 'lucide-react'
import {
  getProfiles, deleteProfile, seedProfiles, createProfile, updateProfile, parseRawUpworkProfile,
  getPortfolioProjects, createPortfolioProject, updatePortfolioProject, deletePortfolioProject
} from '../services/api'
import toast from 'react-hot-toast'

export default function ProfilesPage() {
  const navigate = useNavigate()
  const [profiles, setProfiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [seeding, setSeeding] = useState(false)
  const [expanded, setExpanded] = useState(0)
  const [showAdd, setShowAdd] = useState(false)
  const [showRaw, setShowRaw] = useState(false)

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('all') // all, available, busy, unavailable
  const [selectedSkillFilter, setSelectedSkillFilter] = useState('')

  // Edit Profile Modal
  const [editModal, setEditModal] = useState({ open: false, profile: null })

  // Portfolio case studies mapped by profile_id
  const [portfolioByProfile, setPortfolioByProfile] = useState({})
  const [loadingPortfolio, setLoadingPortfolio] = useState({})
  const [caseStudyModal, setCaseStudyModal] = useState({ open: false, profileId: null, profileName: '', project: null })

  const loadPortfolioForProfile = async (profileId) => {
    setLoadingPortfolio((prev) => ({ ...prev, [profileId]: true }))
    try {
      const { data } = await getPortfolioProjects(profileId)
      setPortfolioByProfile((prev) => ({ ...prev, [profileId]: data || [] }))
    } catch (err) {
      console.error('Failed to load portfolio for profile:', profileId, err)
    } finally {
      setLoadingPortfolio((prev) => ({ ...prev, [profileId]: false }))
    }
  }

  const loadAllPortfolio = async (profilesList) => {
    if (!profilesList || profilesList.length === 0) return
    try {
      const results = await Promise.all(
        profilesList.map(async (p) => {
          try {
            const res = await getPortfolioProjects(p.id)
            return { id: p.id, projects: res.data || [] }
          } catch {
            return { id: p.id, projects: [] }
          }
        })
      )
      const map = {}
      results.forEach(({ id, projects }) => {
        map[id] = projects
      })
      setPortfolioByProfile(map)
    } catch (err) {
      console.error('Error loading portfolio projects', err)
    }
  }

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await getProfiles()
      setProfiles(data || [])
      loadAllPortfolio(data || [])
    } catch {
      toast.error('Could not load profiles')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const handleDelete = async (id, name) => {
    if (!confirm(`Delete profile for ${name}?`)) return
    try {
      await deleteProfile(id)
      toast.success(`${name} deleted`)
      load()
    } catch {
      toast.error('Delete failed')
    }
  }

  const handleDeleteCaseStudy = async (projectId, profileId, projectTitle) => {
    if (!confirm(`Delete project "${projectTitle}"?`)) return
    try {
      await deletePortfolioProject(projectId)
      toast.success('Project deleted')
      loadPortfolioForProfile(profileId)
    } catch {
      toast.error('Could not delete project')
    }
  }

  const handleSeed = async () => {
    setSeeding(true)
    try {
      await seedProfiles()
      toast.success('Sample profiles added!')
      load()
    } catch (err) {
      toast.error('Could not add samples')
    } finally {
      setSeeding(false)
    }
  }

  // Extract top skills across team for quick filter pills
  const availableSkills = useMemo(() => {
    const counts = {}
    profiles.forEach((p) => {
      (p.skills || []).forEach((s) => {
        counts[s] = (counts[s] || 0) + 1
      })
    })
    return Object.keys(counts)
      .sort((a, b) => counts[b] - counts[a])
      .slice(0, 10)
  }, [profiles])

  // Filter profiles based on search query, availability status, and skill filter
  const filteredProfiles = useMemo(() => {
    return profiles.filter((p) => {
      const q = searchQuery.trim().toLowerCase()
      const matchesSearch = !q || (
        p.name?.toLowerCase().includes(q) ||
        p.title?.toLowerCase().includes(q) ||
        p.specialized_role?.toLowerCase().includes(q) ||
        p.skills?.some((s) => s.toLowerCase().includes(q)) ||
        p.location?.toLowerCase().includes(q)
      )

      const status = p.availability_status || 'available'
      const matchesStatus = statusFilter === 'all' || status === statusFilter

      const matchesSkill = !selectedSkillFilter || (
        p.skills?.some((s) => s.toLowerCase() === selectedSkillFilter.toLowerCase())
      )

      return matchesSearch && matchesStatus && matchesSkill
    })
  }, [profiles, searchQuery, statusFilter, selectedSkillFilter])

  const getStatusBadge = (status) => {
    switch (status) {
      case 'busy':
        return {
          label: 'Partially Booked',
          badgeClass: 'bg-amber-50 text-amber-700 border-amber-200/90',
          dotClass: 'bg-amber-500',
        }
      case 'unavailable':
        return {
          label: 'Unavailable',
          badgeClass: 'bg-slate-100 text-slate-600 border-slate-200',
          dotClass: 'bg-slate-400',
        }
      case 'available':
      default:
        return {
          label: 'Available Now',
          badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200/90',
          dotClass: 'bg-emerald-500 animate-pulse',
        }
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 pb-12">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="page-title">Team Freelancer Profiles</h1>
          <p className="page-subtitle">
            Manage your team members, availability status, specialized roles, and portfolio case studies.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button className="btn-secondary text-xs" onClick={load}>
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
          <button
            className="btn-secondary text-xs"
            onClick={handleSeed}
            disabled={seeding}
          >
            {seeding ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5 text-orange-500" />}
            Add Demo Team
          </button>
          <button
            className="btn-primary text-xs"
            onClick={() => { setShowRaw(!showRaw); setShowAdd(false) }}
          >
            <Sparkles className="w-3.5 h-3.5" /> Copy-Paste from Upwork
          </button>
          <button
            className="btn-secondary text-xs"
            onClick={() => { setShowAdd(!showAdd); setShowRaw(false) }}
          >
            <Plus className="w-3.5 h-3.5" /> Add Manually
          </button>
        </div>
      </div>

      {/* Raw Upwork Parser */}
      {showRaw && <RawProfileForm onSuccess={() => { setShowRaw(false); load() }} />}

      {/* Manual Add Form */}
      {showAdd && <AddProfileForm onSuccess={() => { setShowAdd(false); load() }} />}

      {/* Search & Filter Toolbar */}
      {profiles.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm space-y-3">
          <div className="flex flex-col sm:flex-row items-center gap-3">
            {/* Search input */}
            <div className="relative flex-1 w-full">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="text"
                placeholder="Search team by name, specialty, role, or skills..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="input pl-9 text-xs"
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>

            {/* Status Filter Dropdown */}
            <div className="flex items-center gap-2 w-full sm:w-auto shrink-0">
              <Filter className="w-3.5 h-3.5 text-slate-400" />
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="input text-xs py-2 w-full sm:w-44"
              >
                <option value="all">All Statuses ({profiles.length})</option>
                <option value="available">Available Now</option>
                <option value="busy">Partially Booked</option>
                <option value="unavailable">Unavailable</option>
              </select>
            </div>
          </div>

          {/* Quick Skill Filter Chips */}
          {availableSkills.length > 0 && (
            <div className="flex items-center gap-1.5 flex-wrap pt-1 border-t border-slate-100 text-xs text-slate-500">
              <span className="font-semibold text-slate-400 text-[11px] mr-1">Filter by Skill:</span>
              {availableSkills.map((sk) => {
                const isActive = selectedSkillFilter.toLowerCase() === sk.toLowerCase()
                return (
                  <button
                    key={sk}
                    onClick={() => setSelectedSkillFilter(isActive ? '' : sk)}
                    className={`px-2 py-0.5 rounded-full text-[11px] font-medium transition-all ${
                      isActive
                        ? 'bg-orange-500 text-white font-semibold'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {sk}
                  </button>
                )
              })}
              {selectedSkillFilter && (
                <button
                  onClick={() => setSelectedSkillFilter('')}
                  className="text-[11px] text-orange-600 hover:underline font-semibold ml-1"
                >
                  Clear Filter
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {/* List */}
      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-orange-500" />
        </div>
      ) : profiles.length === 0 ? (
        <div className="card text-center py-16 text-slate-400 space-y-3">
          <Users className="w-12 h-12 text-slate-300 mx-auto" />
          <p className="font-bold text-slate-700 text-base">No team profiles added yet</p>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Click "Add Demo Team" to load sample profiles or paste an Upwork profile directly.
          </p>
          <button onClick={handleSeed} className="btn-primary text-xs mt-2">
            Add Demo Team
          </button>
        </div>
      ) : filteredProfiles.length === 0 ? (
        <div className="card text-center py-12 text-slate-400 space-y-2">
          <p className="font-bold text-slate-700 text-sm">No freelancers matched your filter</p>
          <p className="text-xs text-slate-500">Try clearing your search query or skill filter.</p>
          <button
            onClick={() => { setSearchQuery(''); setStatusFilter('all'); setSelectedSkillFilter('') }}
            className="btn-secondary text-xs mt-2"
          >
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredProfiles.map((p, i) => {
            const caseStudies = portfolioByProfile[p.id] || []
            const isLoadingCases = loadingPortfolio[p.id]
            const statusInfo = getStatusBadge(p.availability_status)

            return (
              <div key={p.id} className="card-hover p-6">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-start gap-4">
                    <div className="w-12 h-12 rounded-full bg-orange-100 text-orange-600 font-bold flex items-center justify-center text-base shrink-0">
                      {p.name.charAt(0)}
                    </div>
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="font-bold text-slate-900 text-base">{p.name}</h3>
                        
                        {/* Availability Status Badge */}
                        <span className={`inline-flex items-center gap-1.5 text-[11px] font-semibold border px-2 py-0.5 rounded-full ${statusInfo.badgeClass}`}>
                          <span className={`w-1.5 h-1.5 rounded-full ${statusInfo.dotClass}`} />
                          {statusInfo.label}
                        </span>

                        {/* Specialized Role Tag */}
                        {p.specialized_role && (
                          <span className="flex items-center gap-1 text-[11px] font-semibold text-blue-700 bg-blue-50 border border-blue-200/90 px-2 py-0.5 rounded-full">
                            <Tag className="w-3 h-3 text-blue-500" />
                            {p.specialized_role}
                          </span>
                        )}

                        {/* Agency Tag */}
                        {p.agency && (
                          <span className="text-xs font-semibold text-orange-700 bg-orange-50 border border-orange-200 px-2 py-0.5 rounded-full">
                            {p.agency}
                          </span>
                        )}
                      </div>

                      <p className="text-xs text-slate-500 font-medium">{p.title}</p>
                      
                      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
                        {p.hourly_rate > 0 && (
                          <span className="font-semibold text-slate-800">${p.hourly_rate}/hr</span>
                        )}
                        {p.location && (
                          <span className="flex items-center gap-1">
                            <MapPin className="w-3.5 h-3.5 text-slate-400" />
                            {p.location}
                          </span>
                        )}
                        {p.job_success_score && (
                          <span className="text-green-600 font-semibold">{p.job_success_score}</span>
                        )}
                        {(p.availability || p.total_hours) && (
                          <span className="flex items-center gap-1">
                            <Clock className="w-3.5 h-3.5 text-slate-400" />
                            {p.availability || p.total_hours}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Actions Toolbar */}
                  <div className="flex items-center gap-2 shrink-0">
                    {/* 1-Click Proposal Writer Shortcut */}
                    <button
                      onClick={() => navigate('/proposal', { state: { selectedProfile: p } })}
                      className="btn-primary text-xs py-1.5 px-3 flex items-center gap-1 font-semibold shadow-sm"
                      title="Write Upwork proposal as this freelancer"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      <span className="hidden sm:inline">Write Proposal</span>
                    </button>

                    {/* Edit Profile Button */}
                    <button
                      onClick={() => setEditModal({ open: true, profile: p })}
                      className="p-1.5 text-slate-400 hover:text-slate-800 rounded-lg hover:bg-slate-100 transition-colors"
                      title="Edit Profile Details"
                    >
                      <Pencil className="w-4 h-4" />
                    </button>

                    {/* Expand / Collapse */}
                    <button
                      onClick={() => setExpanded(expanded === i ? null : i)}
                      className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100"
                    >
                      {expanded === i ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>

                    {/* Delete */}
                    <button
                      onClick={() => handleDelete(p.id, p.name)}
                      className="p-1.5 text-slate-400 hover:text-red-500 rounded-lg hover:bg-slate-100 transition-colors"
                      title="Delete Freelancer"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Skills summary */}
                {p.skills && p.skills.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-3 pt-3 border-t border-slate-100">
                    {p.skills.slice(0, 8).map((s) => (
                      <span
                        key={s}
                        onClick={() => setSelectedSkillFilter(s)}
                        className="px-2.5 py-0.5 rounded-md text-xs font-medium bg-slate-100 text-slate-700 hover:bg-slate-200 cursor-pointer transition-colors"
                        title={`Filter team by ${s}`}
                      >
                        {s}
                      </span>
                    ))}
                    {p.skills.length > 8 && (
                      <span className="text-xs text-slate-400 font-medium self-center pl-1">
                        +{p.skills.length - 8} more
                      </span>
                    )}
                  </div>
                )}

                {/* Expanded Overview */}
                {expanded === i && (
                  <div className="mt-4 pt-4 border-t border-slate-100 space-y-5">
                    {/* Bio */}
                    <div>
                      <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">
                        About / Bio
                      </div>
                      <p className="text-xs text-slate-600 leading-relaxed whitespace-pre-line">
                        {p.bio}
                      </p>
                    </div>

                    {/* Employment History Section */}
                    {((p.employment_history && p.employment_history.length > 0) || (p.work_history && p.work_history.length > 0)) && (
                      <div className="space-y-3 pt-2 border-t border-slate-100">
                        <div className="flex items-center gap-2">
                          <Briefcase className="w-4 h-4 text-indigo-600" />
                          <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                            Employment History
                          </h4>
                        </div>
                        <div className="space-y-3">
                          {((p.employment_history && p.employment_history.length > 0) ? p.employment_history : p.work_history).map((wh, whIdx) => (
                            <div key={whIdx} className="bg-slate-50 border border-slate-200/80 rounded-xl p-4 space-y-2 text-xs">
                              <div className="flex items-start justify-between gap-2 flex-wrap border-b border-slate-200/60 pb-2">
                                <div>
                                  <span className="font-bold text-slate-900 text-sm">{wh.role || wh.title}</span>
                                  {wh.company && (
                                    <span className="text-indigo-700 font-bold ml-1.5 text-xs">@ {wh.company}</span>
                                  )}
                                </div>
                                {(wh.dates || wh.period) && (
                                  <span className="text-[11px] font-semibold text-slate-600 bg-white border border-slate-200 px-2.5 py-0.5 rounded-md shadow-xs">
                                    {wh.dates || wh.period}
                                  </span>
                                )}
                              </div>
                              {wh.overview && (
                                typeof wh.overview === 'string' ? (
                                  <div className="space-y-1 pt-1">
                                    <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">Overview:</div>
                                    <p className="text-slate-700 leading-relaxed whitespace-pre-line">{wh.overview}</p>
                                  </div>
                                ) : Array.isArray(wh.overview) ? (
                                  <div className="space-y-1.5 pt-1">
                                    <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">Overview:</div>
                                    <ul className="list-disc list-inside space-y-1.5 text-slate-700 pl-0.5 font-medium leading-relaxed">
                                      {wh.overview.map((item, oIdx) => (
                                        <li key={oIdx}>{item}</li>
                                      ))}
                                    </ul>
                                  </div>
                                ) : null
                              )}
                              {wh.bullets && Array.isArray(wh.bullets) && !wh.overview && (
                                <div className="space-y-1.5 pt-1">
                                  <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">Overview:</div>
                                  <ul className="list-disc list-inside space-y-1.5 text-slate-700 pl-0.5 font-medium leading-relaxed">
                                    {wh.bullets.map((b, bIdx) => (
                                      <li key={bIdx}>{b}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              {wh.description && !wh.overview && (
                                <p className="text-slate-700 leading-relaxed whitespace-pre-line">{wh.description}</p>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Portfolio Projects Section */}
                    <div className="space-y-3 pt-2 border-t border-slate-100">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="flex items-center gap-2">
                            <Award className="w-4 h-4 text-emerald-600" />
                            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                              Portfolio Projects ({caseStudies.length})
                            </h4>
                          </div>
                          <p className="text-[11px] text-slate-500 mt-0.5">
                            Vector-indexed (384d) for deep semantic matching and automatic proposal proof injection.
                          </p>
                        </div>

                        <button
                          onClick={() => setCaseStudyModal({ open: true, profileId: p.id, profileName: p.name, project: null })}
                          className="btn-secondary text-xs py-1.5 px-3 font-semibold text-emerald-700 border-emerald-200 hover:bg-emerald-50"
                        >
                          <Plus className="w-3.5 h-3.5" />
                          Add Project
                        </button>
                      </div>

                      {isLoadingCases ? (
                        <div className="flex justify-center py-6">
                          <Loader2 className="w-5 h-5 animate-spin text-emerald-600" />
                        </div>
                      ) : caseStudies.length === 0 ? (
                        <div className="bg-slate-50 border border-dashed border-slate-200 rounded-xl p-5 text-center space-y-2">
                          <p className="text-xs text-slate-600 font-medium">No portfolio projects added yet for {p.name}.</p>
                          <p className="text-[11px] text-slate-400 max-w-md mx-auto">
                            Adding projects with measurable outcomes improves job matching and automatically inserts proof into generated proposals.
                          </p>
                          <button
                            onClick={() => setCaseStudyModal({ open: true, profileId: p.id, profileName: p.name, project: null })}
                            className="btn-primary text-xs py-1.5 px-3 mt-1"
                          >
                            <Plus className="w-3.5 h-3.5" />
                            Add First Project
                          </button>
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 gap-3">
                          {caseStudies.map((proj) => (
                            <div key={proj.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
                              <div className="flex items-start justify-between gap-3">
                                <div>
                                  <div className="flex items-center gap-2 flex-wrap">
                                    <span className="text-sm font-bold text-slate-900">{proj.title}</span>
                                    {proj.role && (
                                      <span className="text-[11px] font-semibold text-purple-700 bg-purple-50 border border-purple-200/60 px-2.5 py-0.5 rounded-md">
                                        My role: {proj.role}
                                      </span>
                                    )}
                                  </div>
                                </div>

                                <div className="flex items-center gap-1.5 shrink-0">
                                  {proj.live_url && (
                                    <a
                                      href={proj.live_url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="text-xs text-slate-500 hover:text-emerald-700 p-1.5 rounded-lg hover:bg-slate-100 transition"
                                      title="Open Project Link"
                                    >
                                      <ExternalLink className="w-3.5 h-3.5" />
                                    </a>
                                  )}
                                  <button
                                    onClick={() => setCaseStudyModal({ open: true, profileId: p.id, profileName: p.name, project: proj })}
                                    className="text-slate-400 hover:text-indigo-600 p-1.5 rounded-lg hover:bg-slate-100 transition"
                                    title="Edit Project"
                                  >
                                    <Pencil className="w-3.5 h-3.5" />
                                  </button>
                                  <button
                                    onClick={() => handleDeleteCaseStudy(proj.id, p.id, proj.title)}
                                    className="text-slate-400 hover:text-red-500 p-1.5 rounded-lg hover:bg-slate-100 transition"
                                    title="Delete Project"
                                  >
                                    <Trash2 className="w-3.5 h-3.5" />
                                  </button>
                                </div>
                              </div>

                              {/* Project Description */}
                              {(proj.project_description || proj.solution_delivered || proj.problem_statement) && (
                                <div className="space-y-1">
                                  <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">
                                    Project description
                                  </div>
                                  <p className="text-xs text-slate-700 leading-relaxed bg-slate-50/70 p-3 rounded-lg border border-slate-100 whitespace-pre-line">
                                    {proj.project_description || (proj.problem_statement && proj.solution_delivered ? `${proj.problem_statement}\n\n${proj.solution_delivered}` : proj.solution_delivered || proj.problem_statement)}
                                  </p>
                                </div>
                              )}

                              {/* Skills and deliverables */}
                              {proj.skills && proj.skills.length > 0 && (
                                <div className="space-y-1.5">
                                  <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">
                                    Skills and deliverables
                                  </div>
                                  <div className="flex flex-wrap items-center gap-1.5">
                                    {proj.skills.map((s) => (
                                      <span key={s} className="px-2.5 py-1 bg-emerald-50 border border-emerald-200/80 text-emerald-800 text-[11px] font-medium rounded-lg">
                                        {s}
                                      </span>
                                    ))}
                                  </div>
                                </div>
                              )}

                              {/* Project Overview */}
                              {proj.project_overview && (
                                <div className="space-y-1">
                                  <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">
                                    Project Overview
                                  </div>
                                  <p className="text-xs text-slate-700 leading-relaxed bg-slate-50/70 p-3 rounded-lg border border-slate-100 whitespace-pre-line">
                                    {proj.project_overview}
                                  </p>
                                </div>
                              )}

                              {/* Related Builds / Tools */}
                              {(proj.related_builds || (proj.tech_stack && proj.tech_stack.length > 0)) && (
                                <div className="space-y-1">
                                  <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">
                                    Related builds
                                  </div>
                                  <p className="text-xs text-slate-600 bg-slate-50/70 px-3 py-2 rounded-lg border border-slate-100">
                                    {proj.related_builds || (Array.isArray(proj.tech_stack) ? proj.tech_stack.join(' · ') : proj.tech_stack)}
                                  </p>
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}

      {/* Edit Profile Modal */}
      {editModal.open && editModal.profile && (
        <EditProfileModal
          profile={editModal.profile}
          onClose={() => setEditModal({ open: false, profile: null })}
          onSuccess={() => {
            setEditModal({ open: false, profile: null })
            load()
          }}
        />
      )}

      {/* Add / Edit Case Study Modal */}
      {caseStudyModal.open && (
        <AddCaseStudyModal
          profileId={caseStudyModal.profileId}
          profileName={caseStudyModal.profileName}
          project={caseStudyModal.project}
          onClose={() => setCaseStudyModal({ open: false, profileId: null, profileName: '', project: null })}
          onSuccess={() => {
            loadPortfolioForProfile(caseStudyModal.profileId)
            setCaseStudyModal({ open: false, profileId: null, profileName: '', project: null })
          }}
        />
      )}
    </div>
  )
}

function EditProfileModal({ profile, onClose, onSuccess }) {
  const [form, setForm] = useState({
    name: profile.name || '',
    title: profile.title || '',
    specialized_role: profile.specialized_role || '',
    hourly_rate: profile.hourly_rate || '',
    availability_status: profile.availability_status || 'available',
    availability: profile.availability || 'More than 30 hrs/week',
    location: profile.location || '',
    agency: profile.agency || '',
    bio: profile.bio || '',
    skills: (profile.skills || []).join(', '),
  })
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)

  const validateField = (field, val) => {
    let err = ''
    const trimmed = (val || '').toString().trim()
    if (field === 'name') {
      if (!trimmed) err = 'Full Name is required.'
      else if (trimmed.length < 2) err = 'Name must be at least 2 characters.'
      else if (trimmed.length > 120) err = 'Name cannot exceed 120 characters.'
    } else if (field === 'title') {
      if (!trimmed) err = 'Headline / Title is required.'
      else if (trimmed.length < 3) err = 'Title must be at least 3 characters.'
      else if (trimmed.length > 200) err = 'Title cannot exceed 200 characters.'
    } else if (field === 'hourly_rate') {
      if (val !== '' && (isNaN(Number(val)) || Number(val) < 0)) {
        err = 'Hourly rate must be a valid positive number.'
      }
    } else if (field === 'bio') {
      if (!trimmed) err = 'About / Overview Bio is required.'
      else if (trimmed.length < 10) err = 'Bio must be at least 10 characters.'
      else if (trimmed.length > 5000) err = 'Bio cannot exceed 5,000 characters.'
    }
    return err
  }

  const handleChange = (field, val) => {
    setForm(prev => ({ ...prev, [field]: val }))
    if (errors[field]) {
      const err = validateField(field, val)
      setErrors(prev => ({ ...prev, [field]: err || undefined }))
    }
  }

  const handleUpdate = async (e) => {
    e.preventDefault()
    const newErrors = {}
    ;['name', 'title', 'hourly_rate', 'bio'].forEach(f => {
      const err = validateField(f, form[f])
      if (err) newErrors[f] = err
    })

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors)
      const firstErr = Object.values(newErrors)[0]
      toast.error(firstErr || 'Please check the required fields.')
      return
    }

    setSaving(true)
    try {
      const skillsArray = form.skills
        ? form.skills.split(',').map((s) => s.trim()).filter(Boolean)
        : []

      await updateProfile(profile.id, {
        name: form.name.trim(),
        title: form.title.trim(),
        specialized_role: form.specialized_role.trim(),
        hourly_rate: parseFloat(form.hourly_rate) || 0,
        availability_status: form.availability_status,
        availability: form.availability.trim(),
        location: form.location.trim(),
        agency: form.agency.trim(),
        bio: form.bio.trim(),
        skills: skillsArray,
      })

      toast.success('Freelancer updated and vector re-embedded!')
      onSuccess()
    } catch (err) {
      const detail = err.response?.data?.detail
      toast.error(typeof detail === 'string' ? detail : 'Could not update profile. Check backend logs.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm overflow-y-auto">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 max-w-xl w-full p-6 space-y-4 my-8">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div>
            <h3 className="text-base font-bold text-slate-900">
              Edit Freelancer: {profile.name}
            </h3>
            <p className="text-xs text-slate-500">
              Updates credentials and automatically recalculates 384d semantic vector embeddings.
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 p-1 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleUpdate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="label mb-0">Full Name *</label>
                <span className="text-[10px] text-slate-400">{form.name.length}/120</span>
              </div>
              <input
                className={`input ${errors.name ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
                value={form.name}
                onChange={(e) => handleChange('name', e.target.value)}
                required
              />
              {errors.name && (
                <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                  <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                  {errors.name}
                </p>
              )}
            </div>
            <div>
              <label className="label">Hourly Rate ($/hr)</label>
              <input
                type="number"
                className={`input ${errors.hourly_rate ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
                value={form.hourly_rate}
                onChange={(e) => handleChange('hourly_rate', e.target.value)}
                min="0"
                step="0.5"
              />
              {errors.hourly_rate && (
                <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                  <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                  {errors.hourly_rate}
                </p>
              )}
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">Headline / Title *</label>
              <span className="text-[10px] text-slate-400">{form.title.length}/200</span>
            </div>
            <input
              className={`input ${errors.title ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              value={form.title}
              onChange={(e) => handleChange('title', e.target.value)}
              required
            />
            {errors.title && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.title}
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label">Specialized Role / Focus</label>
              <input
                className="input"
                placeholder="e.g. AI Automation Specialist"
                value={form.specialized_role}
                onChange={(e) => handleChange('specialized_role', e.target.value)}
              />
            </div>
            <div>
              <label className="label">Availability Status</label>
              <select
                className="input"
                value={form.availability_status}
                onChange={(e) => handleChange('availability_status', e.target.value)}
              >
                <option value="available">Available Now</option>
                <option value="busy">Partially Booked</option>
                <option value="unavailable">Unavailable / Fully Booked</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label">Weekly Capacity</label>
              <input
                className="input"
                placeholder="e.g. More than 30 hrs/week"
                value={form.availability}
                onChange={(e) => handleChange('availability', e.target.value)}
              />
            </div>
            <div>
              <label className="label">Location</label>
              <input
                className="input"
                placeholder="e.g. San Francisco, USA"
                value={form.location}
                onChange={(e) => handleChange('location', e.target.value)}
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">About / Overview Bio *</label>
              <span className="text-[10px] text-slate-400">{form.bio.length}/5000 (min 10)</span>
            </div>
            <textarea
              className={`textarea ${errors.bio ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              rows={4}
              value={form.bio}
              onChange={(e) => handleChange('bio', e.target.value)}
              required
            />
            {errors.bio && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.bio}
              </p>
            )}
          </div>

          <div>
            <label className="label">Skills (comma-separated)</label>
            <input
              className="input"
              value={form.skills}
              onChange={(e) => handleChange('skills', e.target.value)}
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={onClose}
              className="btn-secondary text-xs py-2 px-4"
              disabled={saving}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn-primary text-xs py-2 px-5"
              disabled={saving}
            >
              {saving ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Updating & Re-embedding...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Save Changes</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

function AddCaseStudyModal({ profileId, profileName, project, onClose, onSuccess }) {
  const isEditing = Boolean(project?.id)
  const [form, setForm] = useState({
    title: project?.title || '',
    role: project?.role || '',
    project_description: project?.project_description || (project?.problem_statement && project?.solution_delivered ? `${project.problem_statement}\n\n${project.solution_delivered}` : project?.solution_delivered || project?.problem_statement || ''),
    skills: project?.skills ? (Array.isArray(project.skills) ? project.skills.join(', ') : project.skills) : '',
    project_overview: project?.project_overview || '',
    related_builds: project?.related_builds || (project?.tech_stack && Array.isArray(project.tech_stack) ? project.tech_stack.join(', ') : project?.tech_stack || ''),
    live_url: project?.live_url || '',
  })
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)

  const validateField = (name, value) => {
    let err = ''
    const trimmed = (value || '').trim()

    if (name === 'title') {
      if (!trimmed) {
        err = 'Project Title is required.'
      } else if (trimmed.length < 3) {
        err = 'Project Title must be at least 3 characters.'
      } else if (trimmed.length > 200) {
        err = 'Project Title cannot exceed 200 characters.'
      }
    } else if (name === 'role') {
      if (trimmed.length > 120) {
        err = 'Role cannot exceed 120 characters.'
      }
    } else if (name === 'project_description') {
      if (!trimmed) {
        err = 'Project Description is required.'
      } else if (trimmed.length < 20) {
        err = `Please provide a more descriptive summary (${trimmed.length}/20 min characters).`
      } else if (trimmed.length > 3000) {
        err = 'Project Description cannot exceed 3,000 characters.'
      }
    } else if (name === 'skills') {
      if (trimmed) {
        const list = trimmed.split(',').map(s => s.trim()).filter(Boolean)
        if (list.length > 30) {
          err = 'Maximum 30 skills allowed.'
        } else if (list.some(s => s.length > 80)) {
          err = 'Individual skills cannot exceed 80 characters each.'
        }
      }
    } else if (name === 'project_overview') {
      if (trimmed.length > 4000) {
        err = 'Project Overview cannot exceed 4,000 characters.'
      }
    } else if (name === 'related_builds') {
      if (trimmed.length > 500) {
        err = 'Related Builds cannot exceed 500 characters.'
      }
    } else if (name === 'live_url') {
      if (trimmed) {
        const urlToTest = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`
        const urlRegex = /^https?:\/\/(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?::\d+)?(?:\/.*)?$/i
        if (!urlRegex.test(urlToTest)) {
          err = 'Please enter a valid URL (e.g. https://example.com or example.com).'
        } else if (urlToTest.length > 500) {
          err = 'URL cannot exceed 500 characters.'
        }
      }
    }
    return err
  }

  const handleChange = (field, value) => {
    setForm(prev => ({ ...prev, [field]: value }))
    if (errors[field]) {
      const err = validateField(field, value)
      setErrors(prev => ({ ...prev, [field]: err || undefined }))
    }
  }

  const handleBlur = (field) => {
    const err = validateField(field, form[field])
    setErrors(prev => ({ ...prev, [field]: err || undefined }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    const newErrors = {}
    const fieldsToValidate = ['title', 'role', 'project_description', 'skills', 'project_overview', 'related_builds', 'live_url']
    fieldsToValidate.forEach(f => {
      const err = validateField(f, form[f])
      if (err) newErrors[f] = err
    })

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors)
      const firstError = Object.values(newErrors)[0]
      toast.error(firstError || 'Please fix the errors in the form.')
      return
    }

    setSaving(true)
    try {
      const skillsArray = form.skills
        ? form.skills.split(',').map((s) => s.trim()).filter(Boolean)
        : []

      let formattedUrl = form.live_url.trim()
      if (formattedUrl && !/^https?:\/\//i.test(formattedUrl)) {
        formattedUrl = `https://${formattedUrl}`
      }

      const payload = {
        profile_id: profileId,
        title: form.title.trim(),
        role: form.role.trim(),
        project_description: form.project_description.trim(),
        skills: skillsArray,
        project_overview: form.project_overview.trim(),
        related_builds: form.related_builds.trim(),
        live_url: formattedUrl,
        // Support matcher and search fallbacks seamlessly
        problem_statement: form.project_description.trim(),
        solution_delivered: form.project_overview.trim() || form.project_description.trim(),
        tech_stack: form.related_builds ? form.related_builds.split(/[,·]/).map((s) => s.trim()).filter(Boolean) : [],
        measurable_outcome: '',
        achievements: [],
        client_industry: '',
        project_type: '',
        github_url: '',
      }

      if (isEditing) {
        await updatePortfolioProject(project.id, payload)
        toast.success('Project updated!')
      } else {
        await createPortfolioProject(payload)
        toast.success('Project saved!')
      }
      onSuccess()
    } catch (err) {
      const detail = err.response?.data?.detail
      let errorMsg = isEditing ? 'Could not update project.' : 'Could not save project.'
      if (typeof detail === 'string') {
        errorMsg = detail
      } else if (Array.isArray(detail) && detail.length > 0) {
        errorMsg = detail.map(d => d.msg || d.loc?.join('.')).join(', ')
      }
      toast.error(errorMsg)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4 bg-slate-900/40 backdrop-blur-sm overflow-hidden">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-2xl w-full flex flex-col max-h-[90vh] overflow-hidden">
        {/* Fixed Header */}
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4 shrink-0 bg-white">
          <div>
            <h3 className="text-base font-bold text-slate-900">
              {isEditing ? `Edit Project: ${form.title || ''}` : `Add Project for ${profileName}`}
            </h3>
            <p className="text-xs text-slate-500">
              Enter verified portfolio project details, role, skills, and overview.
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 p-1.5 rounded-lg hover:bg-slate-100 transition">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scrollable Form Body */}
        <form onSubmit={handleSubmit} id="project-form" className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          {/* Project Title */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">Project Title *</label>
              <span className={`text-[10px] ${form.title.length > 200 ? 'text-red-500 font-bold' : 'text-slate-400'}`}>
                {form.title.length}/200
              </span>
            </div>
            <input
              className={`input font-medium ${errors.title ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              placeholder="e.g. AI Automation n8n - Social Media Content Engine"
              value={form.title}
              onChange={(e) => handleChange('title', e.target.value)}
              onBlur={() => handleBlur('title')}
              required
            />
            {errors.title && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.title}
              </p>
            )}
          </div>

          {/* My Role */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">My Role</label>
              <span className={`text-[10px] ${form.role.length > 120 ? 'text-red-500 font-bold' : 'text-slate-400'}`}>
                {form.role.length}/120
              </span>
            </div>
            <input
              className={`input ${errors.role ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              placeholder="e.g. N8N Expert for AI Automation"
              value={form.role}
              onChange={(e) => handleChange('role', e.target.value)}
              onBlur={() => handleBlur('role')}
            />
            {errors.role && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.role}
              </p>
            )}
          </div>

          {/* Project Description */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">Project Description *</label>
              <span className={`text-[10px] ${form.project_description.length > 3000 ? 'text-red-500 font-bold' : form.project_description.trim().length < 20 ? 'text-amber-500' : 'text-slate-400'}`}>
                {form.project_description.length}/3000 (min 20)
              </span>
            </div>
            <textarea
              className={`textarea leading-relaxed ${errors.project_description ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              rows={4}
              placeholder="e.g. Built a marketing automation system that generates on-brand social media content without letting AI post unsupervised. Team members submit a form with business details, themes, and promotions; the workflow checks the database, and if the brand is new, AI scrapes the company website plus their last 10 Instagram and 10 Facebook posts, then merges and stores everything so it never re-runs."
              value={form.project_description}
              onChange={(e) => handleChange('project_description', e.target.value)}
              onBlur={() => handleBlur('project_description')}
              required
            />
            {errors.project_description && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.project_description}
              </p>
            )}
          </div>

          {/* Skills and Deliverables */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">Skills and Deliverables</label>
              <span className="text-[10px] text-slate-400">Comma-separated</span>
            </div>
            <input
              className={`input ${errors.skills ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              placeholder="e.g. Automation, Social Media Marketing Automation, n8n, Lead Generation Chatbot, AI Implementation"
              value={form.skills}
              onChange={(e) => handleChange('skills', e.target.value)}
              onBlur={() => handleBlur('skills')}
            />
            {errors.skills ? (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.skills}
              </p>
            ) : (
              <p className="text-[11px] text-slate-400 mt-1">Enter skills separated by commas</p>
            )}
          </div>

          {/* Project Overview */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">Project Overview</label>
              <span className={`text-[10px] ${form.project_overview.length > 4000 ? 'text-red-500 font-bold' : 'text-slate-400'}`}>
                {form.project_overview.length}/4000
              </span>
            </div>
            <textarea
              className={`textarea leading-relaxed ${errors.project_overview ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              rows={4}
              placeholder="e.g. AI Social Media Content Engine with Human-in-the-Loop (n8n) - Built a marketing automation system that generates on-brand social media content... Posts are generated and the workflow pauses for human review and editing before anything continues."
              value={form.project_overview}
              onChange={(e) => handleChange('project_overview', e.target.value)}
              onBlur={() => handleBlur('project_overview')}
            />
            {errors.project_overview && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.project_overview}
              </p>
            )}
          </div>

          {/* Related Builds / Tools */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="label mb-0">Related Builds / Tools</label>
              <span className={`text-[10px] ${form.related_builds.length > 500 ? 'text-red-500 font-bold' : 'text-slate-400'}`}>
                {form.related_builds.length}/500
              </span>
            </div>
            <input
              className={`input ${errors.related_builds ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              placeholder="e.g. content automation with ChatGPT & Claude · data scraping · social media marketing automation · Airtable, Notion & Google Sheets workflows · Zapier & Make.com"
              value={form.related_builds}
              onChange={(e) => handleChange('related_builds', e.target.value)}
              onBlur={() => handleBlur('related_builds')}
            />
            {errors.related_builds && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.related_builds}
              </p>
            )}
          </div>

          {/* Live Link */}
          <div>
            <label className="label">Project Link (Optional)</label>
            <input
              className={`input ${errors.live_url ? 'border-red-400 focus:border-red-500 bg-red-50/20' : ''}`}
              placeholder="e.g. https://my-app.com"
              value={form.live_url}
              onChange={(e) => handleChange('live_url', e.target.value)}
              onBlur={() => handleBlur('live_url')}
            />
            {errors.live_url && (
              <p className="text-[11px] text-red-600 font-medium mt-1 flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                {errors.live_url}
              </p>
            )}
          </div>
        </form>

        {/* Fixed Footer */}
        <div className="flex items-center justify-end gap-2 px-6 py-3.5 border-t border-slate-100 shrink-0 bg-slate-50/70">
          <button
            type="button"
            onClick={onClose}
            className="btn-secondary text-xs py-2 px-4"
            disabled={saving}
          >
            Cancel
          </button>
          <button
            type="submit"
            form="project-form"
            className="btn-primary text-xs py-2 px-5"
            disabled={saving}
          >
            {saving ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Saving...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-3.5 h-3.5" />
                <span>Save Project</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  )
}

function AddProfileForm({ onSuccess }) {
  const [form, setForm] = useState({
    name: '',
    title: '',
    specialized_role: '',
    hourly_rate: '',
    availability_status: 'available',
    availability: 'More than 30 hrs/week',
    bio: '',
    skills: ''
  })
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    if (!form.name || !form.title || !form.bio) {
      toast.error('Name, headline, and bio are required')
      return
    }
    setSaving(true)
    try {
      await createProfile({
        name: form.name,
        title: form.title,
        specialized_role: form.specialized_role,
        hourly_rate: parseFloat(form.hourly_rate) || 0,
        availability_status: form.availability_status,
        availability: form.availability,
        bio: form.bio,
        skills: form.skills.split(',').map((s) => s.trim()).filter(Boolean),
      })
      toast.success('Freelancer saved successfully!')
      onSuccess()
    } catch {
      toast.error('Failed to save profile')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="card border-orange-200 bg-orange-50/20 space-y-4">
      <div className="flex items-center gap-2 pb-2 border-b border-orange-100">
        <Plus className="w-4 h-4 text-orange-500" />
        <h2 className="text-sm font-bold text-slate-800">Add New Freelancer</h2>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="label">Full Name *</label>
          <input className="input" placeholder="e.g. Pooja K." value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </div>
        <div>
          <label className="label">Hourly Rate ($)</label>
          <input className="input" type="number" placeholder="e.g. 30" value={form.hourly_rate} onChange={(e) => setForm({ ...form, hourly_rate: e.target.value })} />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="label">Headline / Title *</label>
          <input className="input" placeholder="e.g. AI Automation Specialist | n8n & Make" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
        </div>
        <div>
          <label className="label">Specialized Role</label>
          <input className="input" placeholder="e.g. AI Automation" value={form.specialized_role} onChange={(e) => setForm({ ...form, specialized_role: e.target.value })} />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="label">Availability Status</label>
          <select className="input" value={form.availability_status} onChange={(e) => setForm({ ...form, availability_status: e.target.value })}>
            <option value="available">Available Now</option>
            <option value="busy">Partially Booked</option>
            <option value="unavailable">Unavailable</option>
          </select>
        </div>
        <div>
          <label className="label">Weekly Capacity</label>
          <input className="input" placeholder="e.g. More than 30 hrs/week" value={form.availability} onChange={(e) => setForm({ ...form, availability: e.target.value })} />
        </div>
      </div>

      <div>
        <label className="label">About / Overview *</label>
        <textarea className="textarea" rows={4} placeholder="Describe experience, achievements, and specialties..." value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
      </div>

      <div>
        <label className="label">Skills (separated by commas)</label>
        <input className="input" placeholder="n8n, Make.com, Python, FastAPI" value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} />
      </div>

      <div className="flex justify-end pt-1">
        <button className="btn-primary text-xs" onClick={handleSave} disabled={saving}>
          {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
          <span>{saving ? 'Saving...' : 'Save Freelancer'}</span>
        </button>
      </div>
    </div>
  )
}

function RawProfileForm({ onSuccess }) {
  const [rawText, setRawText] = useState('')
  const [parsed, setParsed] = useState(null)
  const [parsing, setParsing] = useState(false)
  const [saving, setSaving] = useState(false)

  const handleParse = async () => {
    if (!rawText.trim()) {
      toast.error('Please paste text from an Upwork profile')
      return
    }
    setParsing(true)
    try {
      const { data } = await parseRawUpworkProfile(rawText)
      setParsed(data)
      toast.success('Information detected! Review and click Save below.')
    } catch {
      toast.error('Could not parse text. Try typing details manually.')
    } finally {
      setParsing(false)
    }
  }

  const handleSave = async () => {
    if (!parsed) return
    setSaving(true)
    try {
      await createProfile(parsed)
      toast.success('Freelancer saved successfully!')
      onSuccess()
    } catch {
      toast.error('Could not save profile')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="card border-orange-200 bg-orange-50/20 space-y-4">
      <div className="flex items-center gap-2 pb-2 border-b border-orange-100">
        <Sparkles className="w-4 h-4 text-orange-500" />
        <h2 className="text-sm font-bold text-slate-800">Copy-Paste from Upwork Profile</h2>
      </div>

      <p className="text-xs text-slate-500">
        Select all text on an Upwork profile page (Ctrl+A), copy it, and paste it below. We will automatically extract the name, title, rate, skills, and bio.
      </p>

      <textarea
        className="textarea"
        rows={6}
        placeholder="Paste Upwork profile text here..."
        value={rawText}
        onChange={(e) => setRawText(e.target.value)}
      />

      <div className="flex justify-end">
        <button className="btn-secondary text-xs" onClick={handleParse} disabled={parsing}>
          {parsing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-orange-500" />}
          <span>{parsing ? 'Reading Text...' : 'Extract Profile Details'}</span>
        </button>
      </div>

      {parsed && (
        <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3 mt-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-bold text-slate-900">{parsed.name} <span className="text-xs font-normal text-slate-500">({parsed.title})</span></p>
              <p className="text-xs text-slate-500 mt-0.5">${parsed.hourly_rate}/hr • {parsed.location || 'Location not detected'}</p>
            </div>
            <button className="btn-primary text-xs" onClick={handleSave} disabled={saving}>
              {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plus className="w-3.5 h-3.5" />}
              <span>{saving ? 'Saving...' : 'Save to Team'}</span>
            </button>
          </div>
          <p className="text-xs text-slate-600 line-clamp-3 leading-relaxed">{parsed.bio}</p>
        </div>
      )}
    </div>
  )
}

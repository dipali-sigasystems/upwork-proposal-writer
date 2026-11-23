import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Users, Plus, Trash2, Loader2, RefreshCw, ChevronDown, ChevronUp, Sparkles,
  MapPin, Clock, Star, Award, Briefcase, FileText, ExternalLink, TrendingUp, X,
  Pencil, Search, Tag, Filter, CheckCircle2, Send
} from 'lucide-react'
import {
  getProfiles, deleteProfile, seedProfiles, createProfile, updateProfile, parseRawUpworkProfile,
  getPortfolioProjects, createPortfolioProject, deletePortfolioProject
} from '../services/api'
import toast from 'react-hot-toast'

export default function ProfilesPage() {
  const navigate = useNavigate()
  const [profiles, setProfiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [seeding, setSeeding] = useState(false)
  const [expanded, setExpanded] = useState(null)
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
  const [caseStudyModal, setCaseStudyModal] = useState({ open: false, profileId: null, profileName: '' })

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
    if (!confirm(`Delete case study "${projectTitle}"?`)) return
    try {
      await deletePortfolioProject(projectId)
      toast.success('Case study deleted')
      loadPortfolioForProfile(profileId)
    } catch {
      toast.error('Could not delete case study')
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

                        {/* Case Study Count Badge */}
                        {caseStudies.length > 0 && (
                          <span className="flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200/90 px-2 py-0.5 rounded-full">
                            <Award className="w-3 h-3 text-emerald-600" />
                            {caseStudies.length} Case {caseStudies.length === 1 ? 'Study' : 'Studies'}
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

                    {/* Deep Case Studies Section */}
                    <div className="space-y-3 pt-2 border-t border-slate-100">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="flex items-center gap-2">
                            <Award className="w-4 h-4 text-emerald-600" />
                            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                              Portfolio Case Studies & Verified Metrics ({caseStudies.length})
                            </h4>
                          </div>
                          <p className="text-[11px] text-slate-500 mt-0.5">
                            Vector-indexed (384d) for deep semantic matching and automatic proposal proof injection.
                          </p>
                        </div>

                        <button
                          onClick={() => setCaseStudyModal({ open: true, profileId: p.id, profileName: p.name })}
                          className="btn-secondary text-xs py-1.5 px-3 font-semibold text-emerald-700 border-emerald-200 hover:bg-emerald-50"
                        >
                          <Plus className="w-3.5 h-3.5" />
                          Add Case Study
                        </button>
                      </div>

                      {isLoadingCases ? (
                        <div className="flex justify-center py-6">
                          <Loader2 className="w-5 h-5 animate-spin text-emerald-600" />
                        </div>
                      ) : caseStudies.length === 0 ? (
                        <div className="bg-slate-50 border border-dashed border-slate-200 rounded-xl p-5 text-center space-y-2">
                          <p className="text-xs text-slate-600 font-medium">No granular case studies added yet for {p.name}.</p>
                          <p className="text-[11px] text-slate-400 max-w-md mx-auto">
                            Adding projects with measurable outcomes (e.g. "Saved 20 hrs/week", "Processed 500k leads") improves job matching by up to 40% and automatically inserts proof into generated proposals.
                          </p>
                          <button
                            onClick={() => setCaseStudyModal({ open: true, profileId: p.id, profileName: p.name })}
                            className="btn-primary text-xs py-1.5 px-3 mt-1"
                          >
                            <Plus className="w-3.5 h-3.5" />
                            Add First Case Study
                          </button>
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 gap-3">
                          {caseStudies.map((proj) => (
                            <div key={proj.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-2">
                              <div className="flex items-start justify-between gap-3">
                                <div>
                                  <div className="flex items-center gap-2 flex-wrap">
                                    <span className="text-sm font-bold text-slate-900">{proj.title}</span>
                                    {proj.client_industry && (
                                      <span className="text-[10px] font-semibold text-slate-600 bg-slate-100 px-2 py-0.5 rounded-md">
                                        {proj.client_industry}
                                      </span>
                                    )}
                                  </div>
                                </div>

                                <div className="flex items-center gap-2 shrink-0">
                                  {proj.live_url && (
                                    <a
                                      href={proj.live_url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="text-xs text-slate-500 hover:text-emerald-700 p-1"
                                      title="Open Project Link"
                                    >
                                      <ExternalLink className="w-3.5 h-3.5" />
                                    </a>
                                  )}
                                  <button
                                    onClick={() => handleDeleteCaseStudy(proj.id, p.id, proj.title)}
                                    className="text-slate-400 hover:text-red-500 p-1"
                                    title="Delete Case Study"
                                  >
                                    <Trash2 className="w-3.5 h-3.5" />
                                  </button>
                                </div>
                              </div>

                              {/* Problem & Solution */}
                              <div className="space-y-1 text-xs text-slate-600">
                                <p><strong className="text-slate-700">Problem:</strong> {proj.problem_statement}</p>
                                <p><strong className="text-slate-700">Solution:</strong> {proj.solution_delivered}</p>
                              </div>

                              {/* Measurable Outcome Banner */}
                              {proj.measurable_outcome && (
                                <div className="flex items-center gap-2 bg-emerald-50 border border-emerald-200/80 rounded-lg px-3 py-1.5 text-xs text-emerald-800 font-semibold">
                                  <TrendingUp className="w-4 h-4 text-emerald-600 shrink-0" />
                                  <span>Outcome: {proj.measurable_outcome}</span>
                                </div>
                              )}

                              {/* Tech Stack */}
                              {proj.tech_stack && proj.tech_stack.length > 0 && (
                                <div className="flex flex-wrap gap-1 pt-1">
                                  {proj.tech_stack.map((t) => (
                                    <span key={t} className="px-2 py-0.5 bg-slate-100 text-slate-600 text-[10px] font-medium rounded">
                                      {t}
                                    </span>
                                  ))}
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

      {/* Add Case Study Modal */}
      {caseStudyModal.open && (
        <AddCaseStudyModal
          profileId={caseStudyModal.profileId}
          profileName={caseStudyModal.profileName}
          onClose={() => setCaseStudyModal({ open: false, profileId: null, profileName: '' })}
          onSuccess={() => {
            loadPortfolioForProfile(caseStudyModal.profileId)
            setCaseStudyModal({ open: false, profileId: null, profileName: '' })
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
  const [saving, setSaving] = useState(false)

  const handleUpdate = async (e) => {
    e.preventDefault()
    if (!form.name.trim() || !form.title.trim() || !form.bio.trim()) {
      toast.error('Name, headline, and bio are required')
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
      toast.error('Could not update profile. Check backend logs.')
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
              <label className="label">Full Name *</label>
              <input
                className="input"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="label">Hourly Rate ($/hr)</label>
              <input
                type="number"
                className="input"
                value={form.hourly_rate}
                onChange={(e) => setForm({ ...form, hourly_rate: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="label">Headline / Title *</label>
            <input
              className="input"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label">Specialized Role / Focus</label>
              <input
                className="input"
                placeholder="e.g. AI Automation Specialist"
                value={form.specialized_role}
                onChange={(e) => setForm({ ...form, specialized_role: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Availability Status</label>
              <select
                className="input"
                value={form.availability_status}
                onChange={(e) => setForm({ ...form, availability_status: e.target.value })}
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
                onChange={(e) => setForm({ ...form, availability: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Location</label>
              <input
                className="input"
                placeholder="e.g. San Francisco, USA"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="label">About / Overview Bio *</label>
            <textarea
              className="textarea"
              rows={4}
              value={form.bio}
              onChange={(e) => setForm({ ...form, bio: e.target.value })}
              required
            />
          </div>

          <div>
            <label className="label">Skills (comma-separated)</label>
            <input
              className="input"
              value={form.skills}
              onChange={(e) => setForm({ ...form, skills: e.target.value })}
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

function AddCaseStudyModal({ profileId, profileName, onClose, onSuccess }) {
  const [form, setForm] = useState({
    title: '',
    client_industry: '',
    problem_statement: '',
    solution_delivered: '',
    tech_stack: '',
    measurable_outcome: '',
    live_url: '',
  })
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.title.trim() || !form.problem_statement.trim() || !form.solution_delivered.trim() || !form.measurable_outcome.trim()) {
      toast.error('Title, Problem, Solution, and Measurable Outcome are required')
      return
    }

    setSaving(true)
    try {
      const techArray = form.tech_stack
        ? form.tech_stack.split(',').map((s) => s.trim()).filter(Boolean)
        : []

      await createPortfolioProject({
        profile_id: profileId,
        title: form.title.trim(),
        client_industry: form.client_industry.trim() || 'General',
        problem_statement: form.problem_statement.trim(),
        solution_delivered: form.solution_delivered.trim(),
        tech_stack: techArray,
        measurable_outcome: form.measurable_outcome.trim(),
        live_url: form.live_url.trim() || '',
      })

      toast.success('Case study saved and vector embedding generated!')
      onSuccess()
    } catch (err) {
      toast.error('Could not save case study. Check backend logs.')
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
              Add Case Study for {profileName}
            </h3>
            <p className="text-xs text-slate-500">
              Automatically creates a 384d vector embedding for Upwork job matching.
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 p-1 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label">Project Title *</label>
              <input
                className="input"
                placeholder="e.g. B2B Lead Enrichment Engine"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="label">Client Industry</label>
              <input
                className="input"
                placeholder="e.g. SaaS / B2B Marketing"
                value={form.client_industry}
                onChange={(e) => setForm({ ...form, client_industry: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="label">Measurable Outcome / Metric *</label>
            <input
              className="input border-emerald-300 focus:border-emerald-500 bg-emerald-50/20"
              placeholder="e.g. Saved 25 hrs/week and reached 99.8% verification accuracy"
              value={form.measurable_outcome}
              onChange={(e) => setForm({ ...form, measurable_outcome: e.target.value })}
              required
            />
            <p className="text-[11px] text-emerald-700 mt-1">
              💡 Concrete metrics dramatically increase client response rate when cited in proposals.
            </p>
          </div>

          <div>
            <label className="label">Problem Statement *</label>
            <textarea
              className="textarea"
              rows={2}
              placeholder="What obstacle, manual bottleneck, or technical challenge did the client face?"
              value={form.problem_statement}
              onChange={(e) => setForm({ ...form, problem_statement: e.target.value })}
              required
            />
          </div>

          <div>
            <label className="label">Solution Delivered *</label>
            <textarea
              className="textarea"
              rows={2}
              placeholder="What architecture, automated workflow, or tools did you build?"
              value={form.solution_delivered}
              onChange={(e) => setForm({ ...form, solution_delivered: e.target.value })}
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label">Tech Stack (comma-separated)</label>
              <input
                className="input"
                placeholder="e.g. n8n, HubSpot, Python, Hunter.io"
                value={form.tech_stack}
                onChange={(e) => setForm({ ...form, tech_stack: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Live URL / Demo Link (Optional)</label>
              <input
                className="input"
                placeholder="e.g. https://github.com/..."
                value={form.live_url}
                onChange={(e) => setForm({ ...form, live_url: e.target.value })}
              />
            </div>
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
                  <span>Embedding & Saving...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Save & Index Case Study</span>
                </>
              )}
            </button>
          </div>
        </form>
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

import type { Lead } from './types'

export const MOCK_LEADS: Lead[] = [
  { id: 1, name: 'Demo Person A', title: 'HR Manager', company: 'Acme Technologies', location: 'Bengaluru, India', confidence: 86, emailStatus: 'verified', lastObserved: '2026-10-20' },
  { id: 2, name: 'Demo Person B', title: 'Head of Human Resources', company: 'Nimbus Software', location: 'Pune, India', confidence: 72, emailStatus: 'inferred', lastObserved: '2026-10-12' },
  { id: 3, name: 'Demo Person C', title: 'Talent Acquisition Lead', company: 'Orbit Systems', location: 'Hyderabad, India', confidence: 64, emailStatus: 'unavailable', lastObserved: '2026-09-30' },
  { id: 4, name: 'Demo Person D', title: 'HR Business Partner', company: 'Zenith Labs', location: 'Delhi, India', confidence: 48, emailStatus: 'unavailable', lastObserved: '2026-08-18' },
  { id: 5, name: 'Demo Person E', title: 'People Operations Manager', company: 'Kite Analytics', location: 'Mumbai, India', confidence: 91, emailStatus: 'verified', lastObserved: '2026-10-22' },
]
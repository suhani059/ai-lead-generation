export type FieldStatus = 'verified' | 'inferred' | 'unavailable'

export interface Lead {
  id: number
  name: string
  title: string
  company: string
  location: string
  confidence: number
  emailStatus: FieldStatus
  lastObserved: string
}
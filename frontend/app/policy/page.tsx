import type { Metadata } from 'next'
import { PolicyClient } from './client'

export const metadata: Metadata = {
  title: 'NCAP Policy Dashboard | ISRO Platform',
  description: 'National Clean Air Programme — city-level AQI compliance, PM2.5 target tracking, and exceedance analysis.',
}

export default function PolicyPage() {
  return <PolicyClient />
}

import type { Metadata } from 'next'
import { OverviewClient } from './client'

export const metadata: Metadata = {
  title: 'Overview | ISRO AQI & HCHO Platform',
  description: 'National air quality summary — AQI, PM2.5, HCHO hotspots, and active fire statistics across India.',
}

export default function OverviewPage() {
  return <OverviewClient />
}

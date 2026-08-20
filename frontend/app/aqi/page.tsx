import type { Metadata } from 'next'
import { AQIClient } from './client'

export const metadata: Metadata = {
  title: 'AQI Analysis | ISRO Platform',
  description: 'Spatial PM2.5 and AQI map over India with satellite-derived predictions, model selection, and location inspection.',
}

export default function AQIPage() {
  return <AQIClient />
}

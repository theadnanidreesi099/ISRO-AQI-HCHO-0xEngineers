import type { Metadata } from 'next'
import { DataClient } from './client'

export const metadata: Metadata = {
  title: 'Data Status | ISRO Platform',
  description: 'Data source health, pipeline architecture, and scientific limitations of the AQI & HCHO satellite platform.',
}

export default function DataPage() {
  return <DataClient />
}

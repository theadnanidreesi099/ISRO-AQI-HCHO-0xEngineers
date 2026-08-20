import type { Metadata } from 'next'
import { AttributionClient } from './client'

export const metadata: Metadata = {
  title: 'Source Attribution | ISRO Platform',
  description: 'Pollution source region identification using HCHO, fire activity, wind alignment, and ground observation evidence.',
}

export default function AttributionPage() {
  return <AttributionClient />
}

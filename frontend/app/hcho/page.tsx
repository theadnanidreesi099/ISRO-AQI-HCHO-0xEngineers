import type { Metadata } from 'next'
import { HCHOClient } from './client'

export const metadata: Metadata = {
  title: 'HCHO Hotspots | ISRO Platform',
  description: 'Formaldehyde hotspot detection using TROPOMI HCHO column density, DBSCAN spatial clustering, and FIRMS fire correlation.',
}

export default function HCHOPage() {
  return <HCHOClient />
}

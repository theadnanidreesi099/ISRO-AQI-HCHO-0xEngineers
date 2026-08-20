import type { Metadata } from 'next'
import { BiomassClient } from './client'

export const metadata: Metadata = {
  title: 'Biomass Burning | ISRO Platform',
  description: 'Biomass burning impact assessment — fire radiative power, state-wise distribution, stubble burning analysis, and HCHO correlation.',
}

export default function BiomassPage() {
  return <BiomassClient />
}

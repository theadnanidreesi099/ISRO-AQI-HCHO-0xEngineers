import type { Metadata } from 'next'
import { TransportClient } from './client'

export const metadata: Metadata = {
  title: 'Wind Transport | ISRO Platform',
  description: 'Simplified kinematic wind trajectory analysis showing pollutant transport paths from source to destination.',
}

export default function TransportPage() {
  return <TransportClient />
}

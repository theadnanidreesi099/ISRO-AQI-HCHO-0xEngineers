import type { Metadata } from 'next'
import { ModelsClient } from './client'

export const metadata: Metadata = {
  title: 'AI Models | ISRO Platform',
  description: 'Machine learning model performance comparison — Random Forest, XGBoost, and Attention-BiLSTM for PM2.5 prediction.',
}

export default function ModelsPage() {
  return <ModelsClient />
}

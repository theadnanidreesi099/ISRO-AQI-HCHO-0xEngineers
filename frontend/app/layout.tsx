import type { Metadata } from 'next'
import './globals.css'
import { QueryProvider } from '@/components/QueryProvider'
import { Sidebar } from '@/components/Sidebar'
import { Geist } from "next/font/google";
import { cn } from "@/lib/utils";

const geist = Geist({subsets:['latin'],variable:'--font-sans'});

export const metadata: Metadata = {
  title: 'ISRO AQI & HCHO Platform | India Air Quality Dashboard',
  description:
    'AI-driven geospatial platform for Surface AQI estimation and HCHO hotspot detection over India. ' +
    'Powered by TROPOMI, MODIS, ERA5, FIRMS, and CPCB data. Built for ISRO Smart India Hackathon 2024.',
  keywords: ['AQI', 'HCHO', 'India', 'Air Quality', 'ISRO', 'Satellite', 'TROPOMI', 'Formaldehyde'],
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={cn("font-sans", geist.variable)}>
      <body className="bg-space min-h-screen flex">
        <QueryProvider>
          <Sidebar />
          <main className="flex-1 overflow-hidden min-h-screen">
            {children}
          </main>
        </QueryProvider>
      </body>
    </html>
  )
}

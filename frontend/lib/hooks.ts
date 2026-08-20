/**
 * TanStack Query hooks for all data fetching.
 */
'use client'
import { useQuery } from '@tanstack/react-query'
import {
  fetchAQIMap, fetchAQILocation, fetchHCHOHotspots, fetchFireActivity,
  fetchAttribution, fetchModels, fetchDatasetStatus, fetchOverview, fetchTransport,
} from './api'

export function useAQIMap(date?: string, bbox?: {
  lat_min: number; lat_max: number; lon_min: number; lon_max: number
}) {
  return useQuery({
    queryKey: ['aqi-map', date, bbox],
    queryFn: () => fetchAQIMap({ date, ...bbox, limit: 5000 }),
    staleTime: 10 * 60 * 1000,
  })
}

export function useAQILocation(lat: number, lon: number, date?: string) {
  return useQuery({
    queryKey: ['aqi-location', lat, lon, date],
    queryFn: () => fetchAQILocation(lat, lon, date),
    enabled: !!(lat && lon),
  })
}

export function useHCHOHotspots(date?: string) {
  return useQuery({
    queryKey: ['hcho-hotspots', date],
    queryFn: () => fetchHCHOHotspots({ date }),
    staleTime: 10 * 60 * 1000,
  })
}

export function useFireActivity(date?: string) {
  return useQuery({
    queryKey: ['fire-activity', date],
    queryFn: () => fetchFireActivity({ date }),
    staleTime: 10 * 60 * 1000,
  })
}

export function useAttribution(params?: {
  dest_lat: number; dest_lon: number; date?: string
}) {
  return useQuery({
    queryKey: ['attribution', params],
    queryFn: () => fetchAttribution(params!),
    enabled: !!(params?.dest_lat && params?.dest_lon),
  })
}

export function useTransport(params?: {
  source_lat: number; source_lon: number; dest_lat: number; dest_lon: number; date?: string
}) {
  return useQuery({
    queryKey: ['transport', params],
    queryFn: () => fetchTransport(params!),
    enabled: !!(params?.source_lat && params?.dest_lat),
  })
}

export function useModels() {
  return useQuery({
    queryKey: ['models'],
    queryFn: fetchModels,
    staleTime: 30 * 60 * 1000,
  })
}

export function useDatasetStatus() {
  return useQuery({
    queryKey: ['dataset-status'],
    queryFn: fetchDatasetStatus,
    refetchInterval: 60 * 1000,
  })
}

export function useOverview(date?: string) {
  return useQuery({
    queryKey: ['overview', date],
    queryFn: () => fetchOverview(date),
    staleTime: 5 * 60 * 1000,
  })
}

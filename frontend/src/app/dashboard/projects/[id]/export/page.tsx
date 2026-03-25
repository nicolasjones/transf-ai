'use client'

import { useParams, useRouter } from 'next/navigation'
import { ExportModal } from '@/components/export/ExportModal'

export default function ExportPage() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()

  return (
    <ExportModal
      proyectoId={id}
      onClose={() => router.push(`/dashboard/projects/${id}/workspace`)}
    />
  )
}

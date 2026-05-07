import { create } from 'zustand'
import type { FileUploadItem, Invoice } from '@/types'

interface UploadState {
  uploadItems: FileUploadItem[]
  setUploadItems: (items: FileUploadItem[]) => void
  addUploadItems: (items: FileUploadItem[]) => void
  updateUploadItem: (uid: string, updates: Partial<FileUploadItem>) => void
  removeUploadItem: (uid: string) => void
  clearUploadItems: () => void
}

export const useUploadStore = create<UploadState>((set) => ({
  uploadItems: [],

  setUploadItems: (items) => set({ uploadItems: items }),

  addUploadItems: (items) =>
    set((state) => ({
      uploadItems: [...state.uploadItems, ...items],
    })),

  updateUploadItem: (uid, updates) =>
    set((state) => ({
      uploadItems: state.uploadItems.map((item) =>
        item.uid === uid ? { ...item, ...updates } : item
      ),
    })),

  removeUploadItem: (uid) =>
    set((state) => ({
      uploadItems: state.uploadItems.filter((item) => item.uid !== uid),
    })),

  clearUploadItems: () => set({ uploadItems: [] }),
}))

interface InvoiceState {
  selectedInvoice: Invoice | null
  selectedInvoices: Invoice[]
  highlightedField: string | null
  setSelectedInvoice: (invoice: Invoice | null) => void
  setSelectedInvoices: (invoices: Invoice[]) => void
  toggleInvoiceSelection: (invoice: Invoice) => void
  setHighlightedField: (field: string | null) => void
}

export const useInvoiceStore = create<InvoiceState>((set) => ({
  selectedInvoice: null,
  selectedInvoices: [],
  highlightedField: null,

  setSelectedInvoice: (invoice) => set({ selectedInvoice: invoice }),

  setSelectedInvoices: (invoices) => set({ selectedInvoices: invoices }),

  toggleInvoiceSelection: (invoice) =>
    set((state) => {
      const isSelected = state.selectedInvoices.some((i) => i.id === invoice.id)
      return {
        selectedInvoices: isSelected
          ? state.selectedInvoices.filter((i) => i.id !== invoice.id)
          : [...state.selectedInvoices, invoice],
      }
    }),

  setHighlightedField: (field) => set({ highlightedField: field }),
}))

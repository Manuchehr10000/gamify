import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from 'react'

// The settings page's form parts, in the Marketing Forum look: pills, white cards with 20px corners, a royal focus ring
export function Button({ className = '', variant = 'primary', ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'outline' | 'danger' }) {
  const look = {
    primary: 'bg-[#fed046] text-[#14158a] hover:bg-[#f0bc1f]',
    outline: 'border-2 border-[#1e20b6] bg-transparent text-[#1e20b6] hover:bg-[#eef0fb]',
    danger: 'bg-[#c02a1a] text-white hover:bg-[#a32214]',
  }[variant]
  return (
    <button
      className={`inline-flex h-12 items-center justify-center rounded-full px-6 text-base font-semibold transition disabled:opacity-50 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-[#1e20b6] ${look} ${className}`}
      {...props}
    />
  )
}

export function Input({ className = '', ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={`h-12 w-full rounded-xl border border-[#7a7eb0] bg-white px-4 text-base text-[#121436] outline-none focus:border-[#1e20b6] focus:ring-2 focus:ring-[#1e20b6]/25 ${className}`}
      {...props}
    />
  )
}

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-[20px] bg-white p-6 text-[#121436] ${className}`}>{children}</div>
}

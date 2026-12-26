import * as React from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { twMerge } from 'tailwind-merge'
const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 rounded-lg transition-colors disabled:opacity-50 disabled:pointer-events-none focus-visible:ring-2',
  {
    variants: { variant: { default: 'primary', outline: 'outline-btn', ghost: 'ghost' } },
    defaultVariants: { variant: 'default' },
  },
)
export function Button({
  asChild = false,
  variant,
  className,
  ...props
}: React.ComponentProps<'button'> & VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Component = asChild ? Slot : 'button'
  return <Component className={twMerge(buttonVariants({ variant }), className)} {...props} />
}

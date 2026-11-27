// The big title at the top of a page, in the same style as "My boxes" on the home page.

import type { ReactNode } from "react"

type PageTitleProps = {
  title: string
  text?: string
  action?: ReactNode // a button on the right, if the page needs one
}

export default function PageTitle({ title, text, action }: PageTitleProps) {
  return (
    <section className="hero" style={{ marginBottom: 20 }}>
      <div className="hero-top" style={{ marginBottom: 0 }}>
        <div>
          <h1>{title}</h1>
          {text && <p>{text}</p>}
        </div>
        {action}
      </div>
    </section>
  )
}

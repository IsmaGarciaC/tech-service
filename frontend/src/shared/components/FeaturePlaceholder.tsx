type FeaturePlaceholderProps = {
  title: string
  description: string
}

export function FeaturePlaceholder({ title, description }: FeaturePlaceholderProps) {
  return (
    <section className="placeholder" aria-labelledby="page-title">
      <p className="eyebrow">TechService</p>
      <h1 id="page-title">{title}</h1>
      <p>{description}</p>
      <p className="hint">Esta sección se conectará a la API en el siguiente incremento.</p>
    </section>
  )
}

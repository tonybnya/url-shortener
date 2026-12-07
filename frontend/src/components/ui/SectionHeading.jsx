function SectionHeading({ kicker, title }) {
  return (
    <div>
      <p className="font-mono text-sm uppercase tracking-[0.2em]">{kicker}</p>
      <h2 className="mt-3 font-display text-4xl uppercase leading-[1.05] sm:text-5xl">
        {title}
      </h2>
    </div>
  );
}

export default SectionHeading;

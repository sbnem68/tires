// Third-party tire-size lookup by TireShopper, embedded where the visitor needs their tire size.
export default function TireSizeLookup() {
  return (
    <div className="mt-4" data-testid="tire-size-lookup">
      <p className="mb-2 text-sm font-semibold">Find your tire size</p>
      <iframe
        src="https://tireshopper.com/embed/tire-size"
        width="100%"
        height="460"
        style={{ border: 0, maxWidth: 420 }}
        title="Tire size lookup by TireShopper"
        loading="lazy"
        data-testid="tire-size-iframe"
      />
      <p style={{ fontSize: 12 }}>
        <a href="https://tireshopper.com/" target="_blank" rel="noopener noreferrer">
          Tire sizes by TireShopper.com
        </a>
      </p>
    </div>
  );
}

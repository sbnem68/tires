// Third-party tire-size lookup by TireShopper. The wrapper crops the embed's own heading and footer;
// the page supplies the heading, and the TireShopper credit link stays visible below the frame.
export default function TireSizeLookup() {
  return (
    <div className="mt-3" data-testid="tire-size-lookup">
      <div className="max-w-[420px] overflow-hidden rounded-xl" style={{ height: 300 }} data-testid="tire-size-crop">
        <iframe
          src="https://tireshopper.com/embed/tire-size"
          width="100%"
          height="480"
          style={{ border: 0, display: "block", marginTop: -44 }}
          title="Tire size lookup by TireShopper"
          loading="lazy"
          data-testid="tire-size-iframe"
        />
      </div>
      <p style={{ fontSize: 12 }}>
        <a href="https://tireshopper.com/" target="_blank" rel="noopener noreferrer">
          Tire sizes by TireShopper.com
        </a>
      </p>
    </div>
  );
}

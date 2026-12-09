import { ScaleLoader } from "react-spinners";

// Square bars match the RawBlock look; color follows the surrounding text.
export function Spinner({ size = 16 }) {
  return (
    <ScaleLoader
      aria-hidden="true"
      color="currentColor"
      height={size}
      width={Math.max(2, Math.round(size / 5))}
      margin={Math.max(1, Math.round(size / 10))}
      radius={0}
      barCount={3}
    />
  );
}

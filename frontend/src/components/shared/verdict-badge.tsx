import { Badge } from "@/components/ui/badge";
import type { ReviewStatus, Verdict } from "@/lib/types";

export function VerdictBadge({
  verdict,
  mode = "secops",
}: {
  verdict: Verdict;
  mode?: "consumer" | "secops" | "short";
}) {
  if (verdict === "IMPOSTOR_SUSPECTED") {
    const label =
      mode === "consumer"
        ? "Nguy cơ giả mạo cao"
        : mode === "short"
          ? "Nghi giả mạo"
          : "IMPOSTOR_SUSPECTED";
    return (
      <Badge variant="impostor">
        <span
          className="h-1.5 w-1.5 rounded-full"
          style={{ backgroundColor: "var(--bs-imp-dot)" }}
          aria-hidden="true"
        />
        <span>{label}</span>
      </Badge>
    );
  }

  if (verdict === "ABSTAIN_NEEDS_REVIEW") {
    const label =
      mode === "consumer"
        ? "Cần chuyên viên xác minh"
        : mode === "short"
          ? "Cần xác minh"
          : "ABSTAIN_NEEDS_REVIEW";
    return (
      <Badge variant="abstain">
        <span
          className="h-1.5 w-1.5 rounded-full"
          style={{ backgroundColor: "var(--bs-abs-dot)" }}
          aria-hidden="true"
        />
        <span>{label}</span>
      </Badge>
    );
  }

  const label =
    mode === "consumer"
      ? "Chưa phát hiện dấu hiệu giả mạo thương hiệu"
      : mode === "short"
        ? "Chưa thấy giả mạo"
        : "BENIGN";
  return (
    <Badge variant="benign">
      <span
        className="h-1.5 w-1.5 rounded-full"
        style={{ backgroundColor: "var(--bs-ben-dot)" }}
        aria-hidden="true"
      />
      <span>{label}</span>
    </Badge>
  );
}

export function ReviewStatusBadge({ status }: { status: ReviewStatus }) {
  if (status === "CONFIRMED_IMPOSTOR") {
    return <Badge variant="impostor">Đã xác nhận giả mạo</Badge>;
  }
  if (status === "MARKED_BENIGN") {
    return <Badge variant="benign">Không phải mạo danh</Badge>;
  }
  if (status === "FOLLOW_UP") {
    return <Badge variant="abstain">Theo dõi thêm</Badge>;
  }
  return <Badge variant="muted">Chờ duyệt</Badge>;
}

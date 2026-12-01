import type { Schemas } from "../../api/api.generated";

export type RoleId = Schemas["Draft"]["role"];

export const ROLE_LABELS_VI: Record<RoleId, { label: string; hint: string }> = {
  pointer: { label: "Mũi tên chính", hint: "Mũi tên NW, hotspot đầu nhọn" },
  help: { label: "Trợ giúp", hint: "Mũi tên NW + dấu ?, hotspot đầu nhọn" },
  working: { label: "Xử lý nền", hint: "Mũi tên NW tĩnh + hiệu ứng động" },
  busy: { label: "Đang bận", hint: "Biểu tượng tải, hotspot tâm" },
  precision: { label: "Chọn chính xác", hint: "Crosshair rõ nét, tâm giao điểm" },
  text: { label: "Chọn văn bản", hint: "I-beam, hotspot tâm" },
  handwriting: { label: "Viết tay", hint: "Ngòi bút, hotspot đầu bút" },
  unavailable: { label: "Không khả dụng", hint: "Vòng tròn gạch chéo, hotspot tâm" },
  resize_vertical: { label: "Đổi cỡ dọc", hint: "Mũi tên 2 đầu dọc ↕" },
  resize_horizontal: { label: "Đổi cỡ ngang", hint: "Mũi tên 2 đầu ngang ↔" },
  resize_diagonal_nwse: { label: "Đổi cỡ chéo NW-SE", hint: "Mũi tên chéo ↖↘" },
  resize_diagonal_nesw: { label: "Đổi cỡ chéo NE-SW", hint: "Mũi tên chéo ↗↙" },
  move: { label: "Di chuyển", hint: "Mũi tên 4 hướng, hotspot tâm" },
  alternate: { label: "Chọn thay thế", hint: "Mũi tên hướng lên, hotspot đầu nhọn" },
  link: { label: "Liên kết", hint: "Bàn tay chỉ tĩnh, đầu ngón trỏ" },
  location: { label: "Vị trí", hint: "Điểm chọn vị trí" },
  person: { label: "Người dùng", hint: "Điểm chọn người" },
};

export const ALL_17_ROLES: RoleId[] = Object.keys(ROLE_LABELS_VI) as RoleId[];

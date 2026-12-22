import {
  Armchair, Baby, BookOpen, Briefcase, Camera, Car, Dumbbell, Factory, Flower2, Hammer, Laptop, Music, Package,
  PawPrint, Paperclip, Puzzle, Shirt, Sofa, Sparkles, UtensilsCrossed, type LucideIcon,
} from 'lucide-react'

/** Biểu tượng và màu (độ trên vòng màu) của từng danh mục gốc. */
const SECTORS: Record<number, { icon: LucideIcon; hue: number }> = {
  140: { icon: Laptop, hue: 215 },
  1532: { icon: Shirt, hue: 335 },
  1482: { icon: Sparkles, hue: 300 },
  1600: { icon: Armchair, hue: 90 },
  395: { icon: Sofa, hue: 30 },
  653: { icon: Dumbbell, hue: 165 },
  1224: { icon: Hammer, hue: 20 },
  1490: { icon: Baby, hue: 190 },
  679: { icon: Puzzle, hue: 265 },
  791: { icon: Paperclip, hue: 235 },
  378: { icon: Camera, hue: 250 },
  431: { icon: UtensilsCrossed, hue: 10 },
  1698: { icon: PawPrint, hue: 45 },
  250: { icon: Music, hue: 285 },
  859: { icon: Briefcase, hue: 200 },
  1579: { icon: Factory, hue: 140 },
  1394: { icon: Car, hue: 0 },
  755: { icon: BookOpen, hue: 60 },
  803: { icon: Flower2, hue: 320 },
}
const OTHER_SECTOR = { icon: Package, hue: 220 }

export function ItemPicture({ rootCategoryId }: { rootCategoryId: number | null }) {
  const sector = (rootCategoryId === null ? undefined : SECTORS[rootCategoryId]) ?? OTHER_SECTOR
  const Icon = sector.icon
  return (
    <div className="picture" style={{ '--hue': sector.hue }} aria-hidden="true">
      <Icon strokeWidth={1.4} />
    </div>
  )
}

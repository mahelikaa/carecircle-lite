import type { FamilyMember } from '../api'

interface Props {
  family: FamilyMember[]
  onPick: (member: FamilyMember) => void
}

export default function WhoAreYou({ family, onPick }: Props) {
  return (
    <main className="who">
      <h1>Who are you?</h1>
      <p>So the family can see who did each task.</p>
      <div className="choices">
        {family.map((member) => (
          <button key={member.id} type="button" onClick={() => onPick(member)}>
            I'm {member.name}
          </button>
        ))}
      </div>
    </main>
  )
}

import type { Person } from "@oroneta/contract";

/** Nobody signs in. These people do not exist: they are here so that the screens have something to show. */
export const VISITOR = { email: "visitor@port.example", name: "Visitor", role: "admin" } as const;
const person = (name: string, email: string, role: Person["role"], more: Partial<Person>): Person => ({ email, name, role, active: true, changePassword: false, secondFactor: true, recoveryLeft: 10, sessions: 0, ...more });
export const PEOPLE: Person[] = [
  person(VISITOR.name, VISITOR.email, "admin", { secondFactor: false, recoveryLeft: 0, sessions: 1 }),
  person("Control room", "control@port.example", "operator", { sessions: 2 }), person("Night shift", "night@port.example", "operator", { recoveryLeft: 8 }), person("Harbour office", "office@port.example", "viewer", { secondFactor: false, recoveryLeft: 0 }),
];
export const STAFF = Object.fromEntries(PEOPLE.map((p) => [p.email, p.name]));

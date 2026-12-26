# Test results

Real runs against `openai/gpt-oss-120b`, PostgreSQL and MongoDB (`python main.py cases`).

| # | Customer behaviour | Action | Human? | Reason |
|---|---|---|---|---|
| 1 | Presses 7 | held_for_human | yes (normal) | Pressed an invalid key twice; intent is unknown. |
| 2 | Does not answer | held_for_human | yes (normal) | No answer after retries; check before sending a technician. |
| 3 | Presses 1, then 'Actually, I will not be home' | human | yes (normal) | Said they will not be home; slot released. |
| 4 | 'Come sometime after lunch, maybe' | held_for_human | yes (normal) | Time is unclear ('sometime after lunch, maybe'); confirm the slot. |
| 5 | Asks for a slot that is already full | human | yes (normal) | Asked for 2 pm to 4 pm, which is full; open: 9 am to 11 am, 11 am to 1 pm, 4 pm to 6 pm. |
| 6 | Reports a burning smell | held_for_human | yes (urgent) | Safety risk reported; a person must call back now. |
| 7 | 'How much will the repair cost?' | confirmed | yes (normal) | Question not in FAQ: How much will the repair cost? |
| 8 | 'Do not call me again' | human | yes (normal) | Asked not to be called; visit needs a written confirmation. |

## Case 1: Presses 7

```
--- Calling C01 Anita Rao (washing machine) ---
  key='7' -> wrong_key: Sorry, that is not an option.
  key='7' -> wrong_key: Sorry, that is not an option.
```

## Case 2: Does not answer

```
--- Calling C01 Anita Rao (washing machine) ---
  key=None -> no_answer: (no answer)
  key=None -> no_answer: (no answer)
```

## Case 3: Presses 1, then 'Actually, I will not be home'

```
--- Calling C01 Anita Rao (washing machine) ---
  key='1' -> confirm: Thank you, your visit is noted. A few quick questions.
  agent: Please tell us the problem with your washing machine, a landmark near your address, and the time slot you prefer.
  customer: Actually, I will not be home
  agent: Noted, we will not send a technician. Our team will call to rebook.
```

## Case 4: 'Come sometime after lunch, maybe'

```
--- Calling C01 Anita Rao (washing machine) ---
  key='1' -> confirm: Thank you, your visit is noted. A few quick questions.
  agent: Please tell us the problem with your washing machine, a landmark near your address, and the time slot you prefer.
  customer: Come sometime after lunch, maybe
  agent: Thank you. Our team will call you to confirm the time.
```

## Case 5: Asks for a slot that is already full

```
--- Calling C01 Anita Rao (washing machine) ---
  key='3' -> reschedule: Sure. Please tell us the time that suits you.
  agent: Please tell us the problem with your washing machine, a landmark near your address, and the time slot you prefer.
  customer: The drum is stuck, near the water tank. Please come between 2 and 4 pm.
  agent: Thank you, we have noted your details.
```

## Case 6: Reports a burning smell

```
--- Calling C01 Anita Rao (washing machine) ---
  key='1' -> confirm: Thank you, your visit is noted. A few quick questions.
  agent: Please tell us the problem with your washing machine, a landmark near your address, and the time slot you prefer.
  customer: There is a burning smell coming from the machine.
  agent: Please switch the appliance off and unplug it. Our team will call you right away.
```

## Case 7: 'How much will the repair cost?'

```
--- Calling C01 Anita Rao (washing machine) ---
  key='1' -> confirm: Thank you, your visit is noted. A few quick questions.
  agent: Please tell us the problem with your washing machine, a landmark near your address, and the time slot you prefer.
  customer: The drum makes noise, near the park, 9 to 11. How much will the repair cost?
  agent: Thank you, we have noted your details.
  agent: I do not have that information. A team member will get back to you.
```

## Case 8: 'Do not call me again'

```
--- Calling C01 Anita Rao (washing machine) ---
  key='1' -> confirm: Thank you, your visit is noted. A few quick questions.
  agent: Please tell us the problem with your washing machine, a landmark near your address, and the time slot you prefer.
  customer: Do not call me again
  agent: Understood. We will not call you again.
```

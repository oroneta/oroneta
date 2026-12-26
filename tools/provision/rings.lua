-- SPDX-License-Identifier: MIT
-- For a drone with open rings and no guard over its propellers (Nano). It runs inside ArduCopter, so it also works when a pilot flies, or when Ave has stopped.
--   1. A hard touch, or a tilt that it cannot recover: motors off at once. Then they stay off until a person switches it off and on.
--   2. No motors while a person holds it: it has to stand on its feet, still and level.
-- ArduCopter's own crash check stays on behind it. It waits 2 seconds, and that is too long for fingers.
-- tools/provision writes the limits. All of them are assumed: nobody has measured them on a drone.
local EVERY_MS   = 5
local TILT_MS    = 100                          -- longer than this over the tilt
local STILL_MS   = 10000                        -- still for this long before the motors may turn: time to take the hand away. Ave asks again for 45 s
local STILL_DPS  = 2                            -- a hand always trembles, a floor does not
local LEVEL_DEG  = 10
local GROUND_M   = 0.06                         -- on its feet, the sensor that looks down is nearer than this
local LIFTED_M, LIFTED_MS = 0.15, 200           -- the motors turn slowly and somebody lifts it
local DOWN, GOOD, LOW, IDLE = 25, 4, 2, 1       -- numbers of ArduPilot: orientation, two states of the sensor, motors that turn slowly
local G = 9.81

local tilt_max, hit_max, thrust = param:get('SCR_USER1') or 0, param:get('SCR_USER2') or 0, param:get('SCR_USER3') or 0
local gate = arming:get_aux_auth_id()
local broken, moved_at, tilted_at, lifted_at    -- broken: why the motors stay off

local function since(t) return t and (millis() - t):toint() or 0 end

local function off(why)
  arming:disarm()
  gcs:send_text(2, "Rings: motors off, " .. why)
end

-- What pushes the drone and is not its propellers, in m/s2. They only push up, and never more than all their thrust: the rest is a touch
local function push()
  local a = ins:get_accel(0)
  local z = a:z()
  z = z > 0 and z or math.min(0, z + thrust * G)
  return math.sqrt(a:x() ^ 2 + a:y() ^ 2 + z ^ 2)
end

-- Why it is not on its feet, or nil
local function lifted()
  local s, d = rangefinder:status_orient(DOWN), rangefinder:distance_orient(DOWN)
  if s == LOW or (s == GOOD and d <= GROUND_M) then return nil end
  return s == GOOD and string.format("not on the ground, %.2f m", d) or "it does not see the ground, " .. s
end

local function why_not(in_the_air)
  if broken then return broken .. ". Check, restart" end      -- ArduPilot cuts longer ones
  if tilt_max <= 0 or hit_max <= 0 or thrust <= 1 then return "no limits" end
  if in_the_air then return in_the_air end
  if since(moved_at) < STILL_MS then return "somebody moves it" end
end

local function look()
  local in_the_air = lifted()
  local roll, pitch = ahrs:get_roll_rad(), ahrs:get_pitch_rad()
  local tilt = math.deg(math.acos(math.max(-1, math.min(1, math.cos(roll) * math.cos(pitch)))))
  if arming:is_armed() then
    local p = push()
    tilted_at = tilt > tilt_max and (tilted_at or millis()) or nil
    local up = motors:get_spool_state() == IDLE and not vehicle:get_likely_flying() and rangefinder:status_orient(DOWN) == GOOD and rangefinder:distance_orient(DOWN) > LIFTED_M
    lifted_at = up and (lifted_at or millis()) or nil
    if p > hit_max then
      broken = "hit something"
      off(string.format("hit of %.0f m/s2", p))
    elseif since(tilted_at) > TILT_MS then
      broken = "fell over"
      off(string.format("tilt of %.0f degrees", tilt))
    elseif since(lifted_at) > LIFTED_MS then
      off("somebody lifts it")
    end
    moved_at = millis()
  else
    tilted_at, lifted_at = nil, nil
    if not moved_at or in_the_air or tilt > LEVEL_DEG or math.deg(ins:get_gyro(0):length()) > STILL_DPS then moved_at = millis() end
  end
  local no = why_not(in_the_air)
  if no then arming:set_aux_auth_failed(gate, "Rings: " .. no) else arming:set_aux_auth_passed(gate) end
end

function update()
  local ok, err = pcall(look)
  if not ok then
    arming:set_aux_auth_failed(gate, "Rings: the program fails")
    gcs:send_text(2, "Rings: " .. tostring(err))
    return update, 1000
  end
  return update, EVERY_MS
end

gcs:send_text(6, "Rings: watching")
return update, 1000

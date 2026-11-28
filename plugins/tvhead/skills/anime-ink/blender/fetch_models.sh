#!/usr/bin/env bash
# Downloads CC0 VRoid anime base models + extra models from models.json into blender/vrm/ (not stored in git).
set -e
cd "$(dirname "$0")"; mkdir -p vrm; cd vrm
OGA=https://opengameart.org/sites/default/files
for z in base_male base_female hairsample_male hairsample_female sakurada_fumiriya; do
  [ -f "$z.zip" ] || curl -sL -o "$z.zip" "$OGA/$z.zip"
  unzip -o -q "$z.zip" -d "$z"
done
cp base_male/Base_Male.vrm basemale.vrm; cp base_female/Base_Female.vrm basefemale.vrm
cp hairsample_male/HairSample_Male.vrm hairmale.vrm; cp hairsample_female/HairSample_Female.vrm hairfemale.vrm
cp "sakurada_fumiriya/Sakurada Fumiriya.vrm" fumiriya.vrm
GH=https://github.com/Cookieboty/companion-desk-models/releases/download
for n in darkness-shibu sendagaya-shino vita default-character vivi victoria-rubin; do
  [ -f "$n.vrm" ] || curl -sL -o "$n.vrm" "$GH/$n-v1.0.0/$n.vrm"
done
# Extra CC0 / CC-BY / VRM-PL models listed in ../models.json (file  url)
while read -r f u; do [ -s "$f" ] || curl -sfL -o "$f" "$u" || echo "FAILED $f"; done <<'EOF'
pm_devil.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_031/100Avatars_031_Devil.vrm
pm_bloody.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_030/100Avatars_030_Bloody.vrm
pm_skull.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_005/100Avatars_005_Skull.vrm
pm_nightmare.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_015/100Avatars_015_Nightmare.vrm
pm_zombie.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_044/100Avatars_044_Zombie.vrm
pm_mummy.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_036/100Avatars_036_Mummy.vrm
pm_ghost.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_034/100Avatars_034_Ghost.vrm
pm_witch.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_039/100Avatars_039_Witch.vrm
pm_skelly.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_029/100Avatars_029_Skelly.vrm
pm_dracula.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_043/100Avatars_043_Dracula.vrm
pm_wolfman.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_035/100Avatars_035_Wolfman.vrm
pm_muscary.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_076/100Avatars_076_Muscary.vrm
pm_bigbro.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_091/100Avatars_091_BigBro.vrm
pm_franky.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_033/100Avatars_033_Franky.vrm
pm_horrornurse.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_041/100Avatars_041_HorrorNurse.vrm
pm_scarecrow.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_042/100Avatars_042_Scarecrow.vrm
pm_crimsom.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_001/100Avatars_001_Crimsom.vrm
pm_oldmoustache.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_004/100Avatars_004_OldMoustache.vrm
pm_baldman.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_074/100Avatars_074_Baldman.vrm
pm_mafiossini.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_046/100Avatars_046_Mafiossini.vrm
pm_wizzir.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_019/100Avatars_019_Wizzir.vrm
pm_amazonas.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_061/100Avatars_061_Amazonas.vrm
pm_pyresorcerer.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_107/100Avatars_107_PyreSorcerer.vrm
pm_eyefighter.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_168/100Avatars_168_EYEFighter.vrm
pm_eyewizard.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_113/100Avatars_113_EYEWizard.vrm
pm_eyecleric.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_148/100Avatars_148_EYECleric.vrm
pm_eyesummoner.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_149/100Avatars_149_EYESummoner.vrm
pm_alienskeleton.vrm https://raw.githubusercontent.com/PolygonalMind/100Avatars/master/100Avatars_109/100Avatars_109_AlienSkeleton.vrm
pm_baosamurai.vrm https://arweave.net/wmTy-SEXxmlp847i1U1m2GziSGp-4T8qrZ77A32LlY8
pm_evilpendra.vrm https://arweave.net/bpgbtgi23JECF3VkU-F-DpzNbYhX_VNDVgRGYCb2lY8
pm_goodknight.vrm https://arweave.net/GssJhnk0HJsS6u3ZNN6fTk4TEL7g4AbVGoCztUgjAu0
pm_crowley.vrm https://arweave.net/U5J00CQ4NHUkXH7rrM4DTt4Oi3JqkTXKzC2z4oX67qs
pm_buffedwolf.vrm https://arweave.net/dtI-JA5uSmbJVa7w7294T_9AJ_jvfZVQx4QWFzYdvdQ
pm_rippedjimbo.vrm https://arweave.net/vdRezR_hCUxtqmSAGhpHtWWs_YXGhvgK3aQVmwIYaj8
pm_kiba.vrm https://arweave.net/Nf6SIdJuYGYzUMJKNgKq44Zr-lCZS4No_FYtR6BFBYM
pm_fireeye.vrm https://arweave.net/RZJRCIir0engUa_94Naiy95fpg-RRZYiU1v-xKzXAco
pm_yetidude.vrm https://arweave.net/l53NM8fpF0gpcRaeBnouPw0I8mQnHU3Dr8ArX4SmKck
pm_abissaldude.vrm https://arweave.net/RZnWq2e0OQAYbhPEddWQY9sBd8IytCFeJBHVPYIlBMg
pm_dreameater.vrm https://arweave.net/O90eXYu-5ymPHgr0f1vP6lP_DiD0qTwH4hD5Kz8vPzM
pm_jokerdude.vrm https://arweave.net/EpWWN8a-kpLPWdBvLsPj5CNFpMVvSp9Q83y-BSdaK4E
pm_megaangel.vrm https://arweave.net/hFjw4u33v1cjEFl80leP2M8dfRjaJ5UNNmIZp8sIA8Y
pm_goatghost.vrm https://arweave.net/cedA3Is8tZhL86D0Bq5JGVMXtFQXdmqY-xLcd_CuhNY
pm_coolthief.vrm https://arweave.net/aZqq_UIFZSAXVxhcAoul9rmcKDvAJcy-A1K6gnTzHLo
q_demon_a.glb https://static.poly.pizza/0a6480eb-dec2-4530-ae61-71893f2367a2.glb
q_demon_b.glb https://static.poly.pizza/46b52ba4-5d2a-4fc8-85cc-3e980f199141.glb
q_demon_c.glb https://static.poly.pizza/c2e39eb4-4b8e-4d31-b014-d637bf4e15c6.glb
q_demon_blue.glb https://static.poly.pizza/6fbb8914-bd11-45e1-a906-51ace2ca5d2d.glb
q_goblin.glb https://static.poly.pizza/54e0fd61-6898-4b17-b039-8fa656d02954.glb
q_giant.glb https://static.poly.pizza/260aff73-1409-4a45-9746-b078229d8cf3.glb
q_yeti.glb https://static.poly.pizza/7a576374-0dec-4bb4-aa70-24c57e5b52b5.glb
q_orc.glb https://static.poly.pizza/52a479b3-a635-4a23-92cb-6697eaa5eed5.glb
q_orc_grunt.glb https://static.poly.pizza/3076c5f7-9bdf-4c27-8083-f280ee6cd64b.glb
q_ninja_a.glb https://static.poly.pizza/2ed11876-720e-457a-8a69-4a14ba7234dc.glb
q_ninja_b.glb https://static.poly.pizza/42162a27-0aaa-40be-b50e-919776021a11.glb
q_wizard.glb https://static.poly.pizza/d206c071-7934-40eb-9091-35ebdf93c317.glb
q_wizard_anim.glb https://static.poly.pizza/7e77cc7a-eff9-4ebd-90a6-7728c265b092.glb
q_zombie.glb https://static.poly.pizza/c4002f69-6979-42e8-ad6e-2f4e14fc3a9d.glb
q_pirate.glb https://static.poly.pizza/c814c745-1cf5-4d92-bd85-200c66eb7843.glb
q_king.glb https://static.poly.pizza/9a5fae7e-25f1-4d24-8818-b2355c3764fb.glb
q_enemy_large.glb https://static.poly.pizza/7a104a5a-9ff9-4e2e-889f-0de51d6d6195.glb
q_enemy.glb https://static.poly.pizza/6d2fe602-2adf-43d2-aa20-00e68165497d.glb
q_soldier.glb https://static.poly.pizza/1083c1d3-d1d4-4682-adf6-bc516d06ac84.glb
q_suit.glb https://static.poly.pizza/1bd7759c-ab76-4178-8fe6-7706dffa7d5f.glb
q_businessman.glb https://static.poly.pizza/e599abbe-7d73-488c-9d7e-3ead281e705c.glb
q_adventurer.glb https://static.poly.pizza/69689495-028d-4b81-8678-792338a5693e.glb
q_hooded.glb https://static.poly.pizza/3186b8e9-afd5-4d48-846c-b2b530cd23e2.glb
q_punk.glb https://static.poly.pizza/1d368679-1d9a-4d5c-9095-877144b02d00.glb
q_worker.glb https://static.poly.pizza/c0253218-85f2-4d67-b3f2-a4611a7901fe.glb
q_witch.glb https://static.poly.pizza/a43d6661-8a89-4818-a7eb-40e1e8430a4c.glb
q_man_suit.glb https://static.poly.pizza/66b57880-bcb0-479a-8d72-5c3e88afaa39.glb
q_man.glb https://static.poly.pizza/985eacbf-9dde-44b7-9270-4e35c8400b13.glb
q_lightning_wizard.glb https://static.poly.pizza/a036ff10-fca1-4117-be30-fb8ea593daf7.glb
q_dragon_evolved.glb https://static.poly.pizza/90ed3740-d8c4-4910-88ce-ac2ed426022d.glb
q_dragon.glb https://static.poly.pizza/ae5b8510-1fa5-4d53-b943-a4f3b88fb629.glb
q_ghost_skull.glb https://static.poly.pizza/0716bf8e-1894-4a90-8d10-34868975a239.glb
seed-san.vrm https://github.com/vrm-c/vrm-specification/raw/master/samples/Seed-san/vrm/Seed-san.vrm
vrm1-twist-sample.vrm https://github.com/vrm-c/vrm-specification/raw/master/samples/VRM1_Constraint_Twist_Sample/vrm/VRM1_Constraint_Twist_Sample.vrm
EOF
ls -la *.vrm *.glb

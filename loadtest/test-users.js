// The 100 test users' fixed ids (backend/app/core/testusers.py, uid_of). backend/tests/test_loadtest.py checks
// that this list is the real one. The load test refuses to run if a signed-in account is not one of these.
export const TEST_DOMAIN = '@test.nm7.invalid';
export const TEST_USER_IDS = [
  'f23adb95-6149-5877-a97b-5862e7c656ca', 'ea12a0d9-b52e-5a0c-a509-f88b346263ea', '3050141d-0421-5a62-8b14-598568de235d',
  'fe663a2f-1442-5a09-9aa5-6a632076a44b', 'a6381f28-edf0-54aa-a298-ba2d1d2f180d', '0c6fd60b-c33c-580a-9c5e-f22ca2aa2ac7',
  '39f4807f-722b-5c6d-a9f6-d42b3e08ba13', 'e7c2b6ac-0fe6-5f7a-a2e9-1849ff82798c', '8727b85c-6b7c-505f-866b-cdde0385a4ab',
  '2438222f-5dda-59d3-a551-29cddd1c83d3', '9a04f499-e94e-5615-bf4c-f1443d1eaaba', '0ae55be5-32fb-5751-802e-9e6f17e6fb67',
  '10612f27-25c2-5988-9817-dcaeebe06649', '44487af7-95ee-5f85-8b6c-d1c2477ea47c', 'e78f79b7-963b-5ec2-a520-3846471f7a5b',
  '3345f76d-66f6-5279-af49-2c4ea367e56c', '393ec383-523f-5c41-bf2d-8cd4924ec75e', '92931701-a56b-57b9-9306-fdb61e7532fc',
  '83597d51-c9f1-5437-a538-f9471e8f1a96', 'f6d621d7-ce41-5d4b-ad94-c189983b5181', '11edc87c-6fb9-539d-b119-811395c0760d',
  '2f7abda1-5169-5076-be48-32e6178e5172', 'c28908e1-343d-5f2f-9238-8a549f20d036', '1584f52f-adb6-54b8-a430-4527cc7c771d',
  'bc965a61-181f-585e-ba5c-1df80da65129', '76fcd407-b264-5564-9287-1a3e4c099d7b', '33d8517f-f702-56ec-a439-ebefda54cdcf',
  '447f8bef-ad1e-5b05-bc7f-916609c379e4', 'ac27bcdc-2ad4-52e3-a34c-cfff21a3d84f', '474b2838-8bcc-5035-b494-93b0d5ee99af',
  '302018b5-6ac4-539e-b4da-4996a2decb37', '80a2f409-2fca-5a00-9882-afc601721461', 'f45a7546-f0b7-5131-a28c-d1faefa269b2',
  'e54a30bb-4239-5561-b736-3af75456548b', '99fbad36-b22a-5338-8bca-f3a81b9effc5', '9f6bf7b4-e28e-519c-b2b5-e092dd7b9a8a',
  '4a37ea5a-4a98-561b-bc69-b29d4ae93f45', '5ea4183d-841d-58bd-9b8a-eb710a7ba107', '6ed59933-6cdb-5b33-beae-770e5339bb10',
  '737234b4-095e-5f6d-83be-5936cd9d523e', '2008b8f2-703d-58f0-8e8a-c52fd0508264', '8957cdc2-5e37-5715-b70e-a07f67250971',
  '50d3746c-e4bc-51ab-a0e9-fd05af17b52e', 'b0c51346-eadc-55b3-9c01-1cbeb3eed07c', '1e96607b-ac72-551c-90ea-6e1295dbb6b6',
  '7d5bd96c-6eb6-542b-ae53-e95334176284', '6409f8ba-742e-559b-811f-0e5d9ba40a68', 'd3f4bd80-0695-5a61-b912-7ba250dc1ffe',
  '115ae18b-9270-554b-adcd-7752cd21adbb', '06b6d09b-eea1-5c4b-bae6-61bfa0d940ae', '62ef7922-184d-5f89-969e-c10a5c3daa28',
  'f265e22f-1c60-5ad1-b946-4b01c79b7244', 'bbf35f11-4dce-5c56-b5fc-b4b124350524', '45b27d52-d54c-57d4-8761-5fcbfd5408e3',
  'e7153539-b4c6-5f60-9a1c-067c6f457b86', 'ee75d5a8-e974-5aab-ba28-c0db580eb40e', 'b397cd0d-d086-5b68-aa60-99c700adc08d',
  '9ec605c7-1cb3-59b6-8c58-13ae8a99e960', '89f78647-044d-58f2-a288-a5613a8a138f', '0bda69db-8500-542e-8c5b-49a681183b77',
  '2eedfbdd-b6da-5be7-97a7-04a998bc11f0', '87042013-3add-55d1-a0d6-02037bf17d8d', 'f56f8bd7-5f9d-56cf-b478-3ca1fa75d763',
  '19933d6d-34d6-5b25-9c35-71a3c20eac9d', '506932a3-a61b-57a2-a1d3-483b4b0b1f00', 'f8c990ef-afbf-5062-802a-b700a27b53c9',
  '3e7808eb-cef1-56e9-be57-819ba68f0e6d', 'ce34cea7-6f8a-5556-88aa-a9f55038f1ac', '481ceb38-c837-51de-8d7d-d0dfedcf4715',
  '20b1c6ed-442f-5dde-857e-051e8dfbb2b8', '78b4df00-0db5-5b68-9c9e-6e2a423b9eea', '665d7913-6f63-5a92-b932-0a5003dab531',
  'b3909fdd-480a-5a50-9cc6-f83de566645d', '834a2341-aa87-5f9d-b551-cf740953c9d5', '44002550-6b7a-573b-905a-694ed17d0981',
  '94d9757d-394f-5fe2-b720-77fbb5da5fc4', 'd0bd26be-c1d9-58d2-beb1-85e0d3a5e98a', '55b1f41f-df9c-5f5c-8689-2d5fe53b9b3c',
  '479eec52-515c-5910-90cc-6aa72f0c779f', '422e9bf6-59d8-57d4-aa50-e71b1f97d590', '5067ea45-6d02-5a6d-a0a3-913b6e431996',
  '039741a5-a93b-5095-a3ca-72f842ee4951', '2c0ce852-a096-5227-a01f-4975ee136b71', '4bbccd19-ad36-5086-93c1-a0d747b75cc7',
  '7588eaa8-c1b4-5d1d-b1ec-cc6f128258de', '81881ae8-479b-5582-be5d-948a296515cd', '92b07993-5af7-54af-b17c-5b7eab46e163',
  'd5fafd7f-b320-5761-b7f5-8b43bb04bd31', 'e64ce402-2703-5c7d-b38d-58284568c138', 'e0c9b8e4-1c40-5ee0-8e46-69a96c9929db',
  '6daedca9-9eda-51e7-813a-734f9fbbdb24', '5da354d1-a0bb-51bc-bdc8-4a65daea3e6e', 'a7d9b69b-995f-5511-a5ad-1066a3025349',
  '992c4f02-b548-588b-9532-773763f5fe69', 'e3ff6fad-8d90-5252-813a-d5943df2c2b9', 'c9806177-4377-533c-8aa0-1dfcf3ff8a1c',
  'd50cb0c1-6afb-506e-8cb8-41780b02edf0', '58f6e7d2-320e-5152-b85c-d14466b76826', '26c87910-93f0-5cb2-87fe-dd5d47bf102b',
  '5213f8c7-f819-5fd3-8de6-9ef745ce79d6',
];

// Test users 1, 6, 11, ... have no resume (app/admin/test_users.py STAGES); the rest have one to save.
export const WITH_RESUME = Array.from({ length: 100 }, (_, i) => i + 1).filter((n) => (n - 1) % 5 !== 0);

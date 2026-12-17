library ieee;
use ieee.std_logic_1164.all;

package neorv32_imem_image is

type rom_t is array (0 to 255) of std_ulogic_vector(31 downto 0);
constant image_size_c : natural := 204;
constant image_data_c : rom_t := (
x"000002b7",
x"0c828293",
x"30529073",
x"ffed02b7",
x"00028293",
x"ffed0337",
x"00430313",
x"000003b7",
x"00138393",
x"0072a023",
x"111113b7",
x"11138393",
x"00732023",
x"222223b7",
x"22238393",
x"00732023",
x"f00003b7",
x"00238393",
x"00732023",
x"0002a023",
x"000003b7",
x"00138393",
x"0072a023",
x"f0000437",
x"00040413",
x"aaaab3b7",
x"aaa38393",
x"00742023",
x"bbbbc3b7",
x"bbb38393",
x"00742223",
x"f00003b7",
x"00038393",
x"00732023",
x"800003b7",
x"40038393",
x"00732023",
x"000003b7",
x"00338393",
x"0072a023",
x"00000a37",
x"064a0a13",
x"fffa0a13",
x"fe0a1ee3",
x"800004b7",
x"40048493",
x"0004a503",
x"0044a583",
x"0002a603",
x"0000006f",
x"0000006f",
others => (others => '-')
);

end package;

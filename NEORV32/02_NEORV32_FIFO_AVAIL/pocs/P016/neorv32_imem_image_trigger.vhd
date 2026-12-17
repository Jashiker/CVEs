library ieee;
use ieee.std_logic_1164.all;

package neorv32_imem_image is

type rom_t is array (0 to 255) of std_ulogic_vector(31 downto 0);
constant image_size_c : natural := 128;
constant image_data_c : rom_t := (
x"000002b7",
x"07c28293",
x"30529073",
x"fffa00b7",
x"00008093",
x"00000137",
x"00310113",
x"0020a023",
x"000002b7",
x"02828293",
x"fff28293",
x"fe029ee3",
x"00000013",
x"00000013",
x"00000013",
x"00000013",
x"00000013",
x"0040a503",
x"0040a583",
x"0040a603",
x"0040a683",
x"0040a703",
x"0000a783",
x"00000337",
x"02d30313",
x"fff30313",
x"fe031ee3",
x"0040a383",
x"0040a403",
x"0000a483",
x"0000006f",
x"0000006f",
others => (others => '-')
);

end package;

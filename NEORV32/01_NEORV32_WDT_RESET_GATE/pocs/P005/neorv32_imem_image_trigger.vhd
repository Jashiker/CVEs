library ieee;
use ieee.std_logic_1164.all;

package neorv32_imem_image is

type rom_t is array (0 to 255) of std_ulogic_vector(31 downto 0);
constant image_size_c : natural := 100;
constant image_data_c : rom_t := (
x"000002b7",
x"06028293",
x"30529073",
x"fffb02b7",
x"00028293",
x"0002a303",
x"00c37413",
x"000004b7",
x"00c48493",
x"02940263",
x"000003b7",
x"00238393",
x"0072a023",
x"0002a023",
x"0002a303",
x"00000437",
x"00040413",
x"0100006f",
x"0002a303",
x"00000437",
x"00c40413",
x"00040533",
x"000305b3",
x"0000006f",
x"0000006f",
others => (others => '-')
);

end package;

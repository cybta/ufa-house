import { Link } from 'react-router-dom';

const Nav = () => {
  return (
    <nav className='fixed top-0 left-0 z-50 flex w-full justify-center gap-6 py-2'>
      <a href='/HouseScene'>House Scene</a>
      <Link to='/SunPath'>Sun Path</Link>
    </nav>
  );
};

export default Nav;
